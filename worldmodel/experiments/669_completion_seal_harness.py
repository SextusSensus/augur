from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
NAMES=["history-conditioned-decision-learning-campaign","train-only-context-identification","train-only-decision-dataset-policy","train-only-decision-dataset","train-only-value-cross-validation-preregistration","value-cross-validation-authorization","train-only-value-cross-validation","protected-role-commitment","final-ensemble-calibration-preregistration","final-training-authorization","final-history-value-ensemble-training","protected-decision-inputs","calibration-oracle-authorization","protected-calibration-oracle","planning-calibration-authorization","calibrated-planning-gate","protected-decision-oracle-authorization","protected-decision-oracle","protected-decision-evaluation-authorization","protected-decision-evaluation"]
def valid(row):
    body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def main():
    rows=[json.loads((ROOT/f"data/round-669-{name}-evidence.json").read_text()) for name in NAMES];context=json.loads((ROOT/"data/round-669-train-only-context-identification.json").read_text());evaluation=json.loads((ROOT/"data/round-669-protected-decision-evaluation.json").read_text());oracle=json.loads((ROOT/"data/round-669-protected-decision-oracle.json").read_text());progress=json.loads((ROOT/"data/research-to-product-progress.json").read_text());checks=[]
    def check(name,value):checks.append({"name":name,"passed":bool(value)})
    check("twenty_gate_evidence_files_exist",len(rows)==20)
    check("all_gate_evidence_is_content_addressed",all(valid(row) for row in rows))
    check("all_evidence_harnesses_pass",all(row["status"]=="pass" for row in rows))
    check("history_identifies_latent_context",context["metrics"]["16"]["balanced_accuracy"]==1.0 and context["metrics"]["0"]["balanced_accuracy"]<0.35)
    check("decision_dataset_is_exact",rows[3]["simulator_outcome_count"]==3072 and rows[3]["pair_count"]==20408)
    check("cross_validation_qualifies",rows[6]["criteria_passed"]==rows[6]["criteria_total"]==6)
    check("final_training_budget_is_exact",rows[10]["runtime_optimizer_steps"]==3000)
    check("protected_roles_are_disjoint",rows[7]["seed_count"]==328)
    check("choices_were_frozen_before_outcomes",oracle["choices_were_frozen_before_outcomes"] is True)
    check("all_protected_outcomes_replayed",rows[17]["simulator_outcomes_replayed"]==4096 and rows[17]["artifact_sha256"]==oracle["artifact"]["sha256"])
    check("evaluation_replay_is_exact",rows[19]["protected_decision_evaluation_receipt_id"]==evaluation["protected_decision_evaluation_receipt_id"])
    check("all_acceptance_criteria_pass",evaluation["criteria_passed"]==evaluation["criteria_total"]==12 and all(evaluation["acceptance_criteria"].values()))
    check("nominal_and_shift_success_improve",evaluation["role_results"]["nominal_decision_heldout"]["hybrid"]["success_rate"]>evaluation["role_results"]["nominal_decision_heldout"]["analytic"]["success_rate"] and evaluation["role_results"]["latent_shift_decision_heldout"]["hybrid"]["success_rate"]>evaluation["role_results"]["latent_shift_decision_heldout"]["analytic"]["success_rate"])
    check("stress_falls_back_and_constraints_are_zero",evaluation["role_results"]["stress"]["planning_utilization"]["analytic_fallback_fraction"]==1.0 and all(evaluation["role_results"][r]["hybrid"]["constraint_violation_rate"]==0.0 for r in evaluation["role_results"]))
    check("progress_ledger_is_current",progress["through_round"]==669 and progress["active_round"]==670 and progress["weighted_completion_percent"]==97.34 and progress["categories"][14]["completion"]==100)
    check("claim_boundary_remains_nonphysical",evaluation["learned_claim_authorized"] and not evaluation["hardware_dispatch_performed"] and not evaluation["deployment_approved"] and not evaluation["physical_execution_authorized"])
    passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round669.completion-seal-evidence.v1","round":669,"gate":12,"status":"pass" if passed==16 else "fail","scientific_verdict":"sealed_accepted_history_conditioned_simulated_decision_selection","checks":checks,"checks_passed":passed,"checks_total":16,"protected_decision_criteria_passed":evaluation["criteria_passed"],"protected_decision_criteria_total":evaluation["criteria_total"],"simulator_outcome_count":oracle["simulator_outcome_count"],"weighted_completion_percent":97.34,"learned_claim_authorized":True,"authorized_claim":evaluation["authorized_claim"],"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"next_required_evidence":"real simulator-to-hardware execution under an independent safety supervisor, followed by broader task and embodiment generalization"};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-669-completion-seal-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
