from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.variable_scene_reasoning_contract import canonical


EVIDENCE = [
    ROOT / "data/round-667-fresh-physical-decision-campaign-evidence.json",
    ROOT / "data/round-667-fresh-physical-decision-seed-role-evidence.json",
    ROOT / "data/round-667-fresh-physical-decision-collection-evidence.json",
    ROOT / "data/round-667-fresh-physical-decision-typed-materialization-evidence.json",
    ROOT / "data/round-667-fresh-physical-decision-analytic-prior-evidence.json",
    ROOT / "data/round-667-fresh-physical-decision-preregistration-evidence.json",
    ROOT / "data/round-667-training-execution-authorization-evidence.json",
    ROOT / "data/round-667-fresh-physical-decision-training-evidence.json",
    ROOT / "data/round-667-preoutcome-selection-authorization-evidence.json",
    ROOT / "data/round-667-preoutcome-selection-evidence.json",
    ROOT / "data/round-667-prediction-blind-authorization-evidence.json",
    ROOT / "data/round-667-prediction-blind-evaluation-evidence.json",
    ROOT / "data/round-667-decision-oracle-authorization-evidence.json",
    ROOT / "data/round-667-decision-oracle-evidence.json",
]
PREDICTION = ROOT / "data/round-667-fresh-physical-prediction-blind-evaluation.json"
DECISION = ROOT / "data/round-667-fresh-physical-decision-oracle.json"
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

    check("fourteen_gate_evidence_files_exist", len(rows) == 14)
    check("all_gate_evidence_is_content_addressed", all(self_valid(row) for row in rows))
    check("all_evidence_harnesses_pass", all(row["status"] == "pass" for row in rows))
    check("training_budget_is_exact", rows[7]["optimizer_steps_completed_runtime"] == 4800)
    check("training_replay_is_deterministic", any(row["name"] == "full_training_replay_is_byte_identical_and_inputs_immutable" and row["passed"] for row in rows[7]["checks"]))
    check("prediction_population_is_exact", prediction["roles"]["prediction_heldout"]["episode_count"] == 64 and prediction["roles"]["stress"]["episode_count"] == 32)
    check("prediction_result_is_preserved", prediction["criteria_passed"] == 8 and prediction["criteria_total"] == 12 and not prediction["accepted"])
    nominal = prediction["roles"]["prediction_heldout"]["metrics"]
    check("nominal_gated_model_fixes_round666_failure", nominal["bounded_gated_hybrid"]["1"]["normalized_rmse"] < nominal["learned_only"]["1"]["normalized_rmse"])
    check("stress_and_abstention_failures_are_preserved", all(not prediction["acceptance_criteria"][name] for name in ("stress", "abstention_retention", "abstention_error_separation")))
    check("decision_oracle_population_is_exact", decision["scene_count"] == 64 and decision["simulator_outcome_count"] == 576)
    check("decision_result_is_preserved", decision["criteria_passed"] == 3 and decision["criteria_total"] == 5 and not decision["accepted"])
    check("decision_benchmark_limitation_is_preserved", all(row["success_rate"] == 0 for row in decision["metrics"].values()) and decision["metrics"]["random_choice"]["mean_realized_goal_distance"] == min(row["mean_realized_goal_distance"] for row in decision["metrics"].values()))
    check("conjunctive_campaign_verdict_is_negative", not prediction["accepted"] and not decision["accepted"])
    check("same_campaign_retry_is_forbidden", prediction["prediction_heldout_targets_opened"] and decision["decision_outcomes_opened"])
    check("progress_ledger_is_current", progress["through_round"] == 667 and progress["weighted_completion_percent"] == 97.04 and progress["categories"][14]["completion"] == 90)
    check("no_learned_hardware_safety_or_deployment_authority", not prediction["learned_claim_authorized"] and not decision["learned_claim_authorized"] and not decision["hardware_dispatch_performed"] and not decision["deployment_approved"] and not decision["physical_execution_authorized"])

    passed = sum(row["passed"] for row in checks)
    evidence = {
        "schema": "worldmodel.round667.completion-seal-evidence.v1",
        "round": 667,
        "gate": 15,
        "status": "pass" if passed == 16 else "fail",
        "scientific_verdict": "sealed_valid_negative_prediction_and_decision_experiment",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "prediction_criteria_passed": 8,
        "prediction_criteria_total": 12,
        "decision_criteria_passed": 3,
        "decision_criteria_total": 5,
        "simulator_outcome_count": 576,
        "weighted_completion_percent": 97.04,
        "learned_claim_authorized": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
        "next_required_evidence": "fresh preregistered campaign with train-only feasibility qualification and new protected prediction, stress, and decision populations",
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-667-completion-seal-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
