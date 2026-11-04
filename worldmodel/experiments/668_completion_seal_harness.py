from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.variable_scene_reasoning_contract import canonical


EVIDENCE = [
    ROOT / "data/round-668-feasible-robust-decision-campaign-evidence.json",
    ROOT / "data/round-668-train-only-decision-feasibility-evidence.json",
    ROOT / "data/round-668-seed-role-commitment-evidence.json",
    ROOT / "data/round-668-structured-collection-evidence.json",
    ROOT / "data/round-668-typed-materialization-evidence.json",
    ROOT / "data/round-668-train-only-analytic-prior-evidence.json",
    ROOT / "data/round-668-vector-gated-ensemble-preregistration-evidence.json",
    ROOT / "data/round-668-training-execution-authorization-evidence.json",
    ROOT / "data/round-668-vector-gated-ensemble-training-evidence.json",
    ROOT / "data/round-668-preoutcome-selection-authorization-evidence.json",
    ROOT / "data/round-668-preoutcome-selection-evidence.json",
    ROOT / "data/round-668-prediction-blind-authorization-evidence.json",
    ROOT / "data/round-668-prediction-blind-evaluation-evidence.json",
    ROOT / "data/round-668-decision-oracle-authorization-evidence.json",
    ROOT / "data/round-668-decision-oracle-evidence.json",
]
PREDICTION = ROOT / "data/round-668-robust-prediction-blind-evaluation.json"
DECISION = ROOT / "data/round-668-feasible-robust-decision-oracle.json"
PROGRESS = ROOT / "data/research-to-product-progress.json"


def self_valid(row: dict) -> bool:
    body = dict(row)
    identity = body.pop("evidence_identity", None)
    return identity == hashlib.sha256(canonical(body)).hexdigest()


def main() -> int:
    rows = [json.loads(path.read_text()) for path in EVIDENCE]
    prediction = json.loads(PREDICTION.read_text())
    decision = json.loads(DECISION.read_text())
    progress = json.loads(PROGRESS.read_text())
    checks: list[dict] = []

    def check(name: str, value: bool) -> None:
        checks.append({"name": name, "passed": bool(value)})

    check("fifteen_gate_evidence_files_exist", len(rows) == 15)
    check("all_gate_evidence_is_content_addressed", all(self_valid(row) for row in rows))
    check("all_evidence_harnesses_pass", all(row["status"] == "pass" for row in rows))
    check("train_only_feasibility_qualified_before_protected_roles", rows[1]["qualified_horizon_steps"] == 80 and rows[2]["campaign_simulator_calls_performed"] is False)
    check("five_roles_are_disjoint", any(row["name"] == "campaign_namespace_has_576_seeds" and row["passed"] for row in rows[2]["checks"]) and any(row["name"] == "partition_is_unique_complete_and_immutable" and row["passed"] for row in rows[2]["checks"]))
    check("training_budget_is_exact", rows[8]["optimizer_steps_completed_runtime"] == 15000)
    check("training_replay_is_deterministic", any(row["name"] == "full_training_and_calibration_replay_is_byte_identical_and_inputs_immutable" and row["passed"] for row in rows[8]["checks"]))
    check("prediction_population_is_exact", prediction["roles"]["prediction_heldout"]["episode_count"] == 96 and prediction["roles"]["stress"]["episode_count"] == 64)
    check("prediction_result_is_preserved", prediction["criteria_passed"] == 10 and prediction["criteria_total"] == 17 and not prediction["accepted"])
    check("latent_shift_failure_is_preserved", not prediction["acceptance_criteria"]["stress_h1"] and not prediction["acceptance_criteria"]["stress_coverage"])
    check("decision_oracle_population_is_exact", decision["scene_count"] == 96 and decision["simulator_outcome_count"] == 1536)
    check("decision_result_is_preserved", decision["criteria_passed"] == 1 and decision["criteria_total"] == 6 and not decision["accepted"])
    check("decision_ranking_failure_is_preserved", decision["metrics"]["vector_gated_hybrid"]["success_rate"] == 0 and decision["metrics"]["analytic_prior"]["success_rate"] > 0.60)
    check("same_campaign_retry_is_forbidden", prediction["prediction_heldout_targets_opened"] and decision["decision_outcomes_opened"])
    check("progress_ledger_is_current", progress["through_round"] == 668 and progress["weighted_completion_percent"] == 97.19 and progress["categories"][14]["completion"] == 95)
    check("no_learned_hardware_safety_or_deployment_authority", not prediction["learned_claim_authorized"] and not decision["learned_claim_authorized"] and not decision["hardware_dispatch_performed"] and not decision["deployment_approved"] and not decision["physical_execution_authorized"])

    passed = sum(row["passed"] for row in checks)
    evidence = {
        "schema": "worldmodel.round668.completion-seal-evidence.v1",
        "round": 668,
        "gate": 16,
        "status": "pass" if passed == 16 else "fail",
        "scientific_verdict": "sealed_valid_negative_robust_prediction_and_decision_experiment",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "prediction_criteria_passed": 10,
        "prediction_criteria_total": 17,
        "decision_criteria_passed": 1,
        "decision_criteria_total": 6,
        "simulator_outcome_count": 1536,
        "weighted_completion_percent": 97.19,
        "learned_claim_authorized": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
        "next_required_evidence": "fresh history-conditioned decision-aware campaign with train-only candidate outcomes and new unopened protected roles",
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-668-completion-seal-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
