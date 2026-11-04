from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
AUTH_PATH = ROOT / "build-round676-evaluation" / "protected-authorization.json"
AUTH_VERIFY_PATH = ROOT / "build-round676-evaluation" / "protected-authorization-verification.json"
RECEIPT_PATH = ROOT / "build-round676-evaluation" / "protected-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round676-evaluation" / "protected-result.json"
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
CALIBRATION_PATH = ROOT / "build-round676-evaluation" / "calibration-result.json"
DECISION_RULE_PATH = ROOT / "build-round676-evaluation" / "decision-rule-seal.json"
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
RUNNER_PATH = ROOT / "evaluate_round676_protected_once.py"
OUT_PATH = ROOT / "build-round676-evaluation" / "protected-result-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def mean(values: list[float]) -> float:
    return float(np.mean(values))


def physics(row: dict) -> float:
    return float(np.mean([row["object_position_rmse_m"] / 0.01, row["quaternion_angle_rad"] / math.pi, row["static_drift_m"] / 0.01]))


def wilson_lower(correct: int, total: int, z: float = 1.959963984540054) -> float:
    p = correct / total
    denominator = 1.0 + z * z / total
    center = p + z * z / (2.0 * total)
    radius = z * math.sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total))
    return (center - radius) / denominator


def finite_tree(value: object) -> bool:
    if isinstance(value, dict):
        return all(finite_tree(item) for item in value.values())
    if isinstance(value, list):
        return all(finite_tree(item) for item in value)
    if isinstance(value, float):
        return math.isfinite(value)
    return True


def main() -> None:
    authorization = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    auth_verify = json.loads(AUTH_VERIFY_PATH.read_text(encoding="utf-8"))
    receipt = json.loads(RECEIPT_PATH.read_text(encoding="utf-8"))
    result = json.loads(RESULT_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    decision_rule = json.loads(DECISION_RULE_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    expected_keys = [(role, task, episode) for role in protocol["evaluation_order"][1:] for task, rows in custody["role_episode_ids"].items() for episode in rows[role]]
    observed_keys = [(row["role"], row["task"], row["episode_id"]) for row in result["episode_commitments"]]
    within, stress, decision = result["within_domain_episode_results"], result["stress_episode_results"], result["decision_episode_results"]
    thresholds = calibration["rollout_conformal_thresholds"]
    horizon_keys = [str(value) for value in protocol["rollout"]["horizons"]]
    conformal_hits = [row["primary"][horizon]["normalized_rmse"] <= thresholds[row["task"]][horizon] for row in within for horizon in horizon_keys]
    primary_h1 = [row["primary"]["1"]["normalized_rmse"] for row in within]
    primary_h8 = [row["primary"]["8"]["normalized_rmse"] for row in within]
    recomputed = {
        "within_episode_conformal_coverage": mean([float(value) for value in conformal_hits]),
        "one_step_primary_vs_persistence_ratio": mean(primary_h1) / mean([row["primary"]["1"]["persistence_normalized_rmse"] for row in within]),
        "one_step_primary_vs_state_only_ratio": mean(primary_h1) / mean([row["state_only_h1"]["normalized_rmse"] for row in within]),
        "one_step_primary_vs_permuted_action_ratio": mean(primary_h1) / mean([row["permuted_action_h1"]["normalized_rmse"] for row in within]),
        "horizon8_primary_vs_one_step_only_ratio": mean(primary_h8) / mean([row["one_step_only_h8"]["normalized_rmse"] for row in within]),
        "physics_composite_primary_vs_no_physics_ratio": mean([physics(row["primary"]["1"]) for row in within]) / mean([physics(row["no_physics_h1"]) for row in within]),
        "shared_vs_specialist_horizon8_ratio_each_task": {task: mean([row["primary"]["8"]["normalized_rmse"] for row in within if row["task"] == task]) / mean([row["specialist_h8"]["normalized_rmse"] for row in within if row["task"] == task]) for task in custody["role_episode_ids"]},
        "calibrated_interval_coverage": mean([row["calibrated_interval"]["coverage_90"] for row in within]),
        "calibrated_interval_width_normalized": mean([row["calibrated_interval"]["interval_width_normalized"] for row in within]),
        "stress_designated_median_vs_within_ratio": float(np.median([row["primary"]["8"]["normalized_rmse"] for row in stress])) / float(np.median(primary_h8)),
        "action_identification_correct": sum(row["correct"] for row in decision),
        "action_identification_total": sum(row["total"] for row in decision),
    }
    recomputed["action_identification_accuracy"] = recomputed["action_identification_correct"] / recomputed["action_identification_total"]
    recomputed["action_identification_wilson_lower"] = wilson_lower(recomputed["action_identification_correct"], recomputed["action_identification_total"])
    recomputed["action_identification_mean_true_advantage"] = sum(row["mean_true_advantage"] * row["total"] for row in decision) / recomputed["action_identification_total"]
    base_correct = sum(row["base_no_ranking"]["correct"] for row in decision)
    base_total = sum(row["base_no_ranking"]["total"] for row in decision)
    base_advantage = sum(row["base_no_ranking"]["mean_true_advantage"] * row["base_no_ranking"]["total"] for row in decision) / base_total
    attribution = {
        "ranked_primary_vs_base_no_ranking_one_step_ratio": mean(primary_h1) / mean([row["base_no_ranking_h1"]["normalized_rmse"] for row in within]),
        "ranked_action_accuracy_minus_base_no_ranking": recomputed["action_identification_accuracy"] - base_correct / base_total,
        "ranked_action_mean_true_advantage_minus_base_no_ranking": recomputed["action_identification_mean_true_advantage"] - base_advantage,
        "base_no_ranking_action_accuracy": base_correct / base_total,
        "base_no_ranking_action_mean_true_advantage": base_advantage,
    }
    limits = protocol["acceptance"]
    expected_gates = {
        "all_outputs_finite": finite_tree({"within": within, "stress": stress, "decision": decision, "statistics": recomputed, "attribution": attribution}),
        "within_episode_conformal_coverage": recomputed["within_episode_conformal_coverage"] >= limits["within_episode_conformal_coverage_min"],
        "one_step_primary_vs_persistence": recomputed["one_step_primary_vs_persistence_ratio"] <= limits["one_step_primary_vs_persistence_ratio_max"],
        "one_step_primary_vs_state_only": recomputed["one_step_primary_vs_state_only_ratio"] <= limits["one_step_primary_vs_state_only_ratio_max"],
        "one_step_primary_vs_permuted_action": recomputed["one_step_primary_vs_permuted_action_ratio"] <= limits["one_step_primary_vs_permuted_action_ratio_max"],
        "horizon8_primary_vs_one_step_only": recomputed["horizon8_primary_vs_one_step_only_ratio"] <= limits["horizon8_primary_vs_one_step_only_ratio_max"],
        "physics_composite_primary_vs_no_physics": recomputed["physics_composite_primary_vs_no_physics_ratio"] <= limits["physics_composite_primary_vs_no_physics_ratio_max"],
        "shared_vs_specialist_horizon8_each_task": all(value <= limits["shared_vs_specialist_horizon8_ratio_max_each_task"] for value in recomputed["shared_vs_specialist_horizon8_ratio_each_task"].values()),
        "calibrated_interval_coverage": limits["calibrated_interval_coverage_min"] <= recomputed["calibrated_interval_coverage"] <= limits["calibrated_interval_coverage_max"],
        "stress_designated_median_vs_within": recomputed["stress_designated_median_vs_within_ratio"] <= limits["stress_designated_median_vs_within_ratio_max"],
        "action_identification_wilson_lower": recomputed["action_identification_wilson_lower"] > protocol["action_identification"]["chance_rate"],
        "action_identification_mean_true_advantage": recomputed["action_identification_mean_true_advantage"] > 0.0,
    }
    failed_gates = [key for key, value in expected_gates.items() if not value]
    checks = {
        "authorization_verification_passed": auth_verify["passed"] and auth_verify["authorization_id"] == authorization["authorization_id"],
        "receipt_identity_exact": receipt["receipt_id"] == canonical({key: value for key, value in receipt.items() if key != "receipt_id"}),
        "receipt_bound_and_consumed_before_open": receipt["authorization_id"] == authorization["authorization_id"] and receipt["consumed"] is True and receipt["consumed_before_hdf5_group_open"] is True,
        "zero_retry": receipt["retry_authorized"] is False and result["retry_authorized"] is False,
        "result_identity_exact": result["result_id"] == canonical({key: value for key, value in result.items() if key != "result_id"}),
        "runner_protocol_custody_exact": result["runner_sha256"] == authorization["runner_sha256"] == sha(RUNNER_PATH) and result["protocol_sha256"] == authorization["protocol_sha256"] == sha(PROTOCOL_PATH) and result["custody_id"] == custody["custody_id"],
        "calibration_decision_rule_exact": result["calibration_id"] == calibration["calibration_id"] and result["decision_rule_id"] == decision_rule["decision_rule_id"],
        "role_order_exact": result["role_execution_order"] == ["within_domain_test", "stress_test", "decision_test"],
        "exact_ninety_protected_keys": result["protected_episode_count"] == len(observed_keys) == 90 and observed_keys == expected_keys and len(set(observed_keys)) == 90,
        "native_array_commitments_present": all(set(row["arrays"]) == {"state", "action", "terminated", "truncated"} and all(isinstance(value, str) and len(value) == 64 for value in row["arrays"].values()) for row in result["episode_commitments"]),
        "result_role_counts_exact": len(within) == len(stress) == len(decision) == 30,
        "statistics_recomputed_exact": recomputed == result["statistics"],
        "attribution_recomputed_exact": attribution == result["attribution_diagnostics"],
        "gates_recomputed_exact": expected_gates == result["acceptance_gates"],
        "atomic_acceptance_exact": result["conjunctive_verdict"] is True and result["passed"] is True and result["verdict"] == "accepted" and result["gates_passed"] == result["gates_total"] == 12 and failed_gates == [],
        "ranking_attribution_positive": attribution["ranked_action_accuracy_minus_base_no_ranking"] > 0 and attribution["ranked_action_mean_true_advantage_minus_base_no_ranking"] > 0 and attribution["ranked_primary_vs_base_no_ranking_one_step_ratio"] < 1,
        "all_outputs_finite": finite_tree(result),
        "no_selection_or_refit": result["model_or_checkpoint_selection_performed"] is False and result["threshold_refit_performed"] is False,
        "claim_ceiling_exact": result["maximum_positive_claim_if_accepted"] == protocol["maximum_positive_claim_if_all_gates_pass"] and result["claims_forbidden"] == protocol["claims_forbidden"],
        "claim_boundary_nonphysical": all(term in result["claim_boundary"].lower() for term in ("bounded same-simulator", "no hardware competence", "physical execution authority")),
    }
    passed = all(checks.values())
    evidence = {
        "schema_version": 1, "round": 676, "gate": "protected_result_independent_verification",
        "passed": passed, "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "protected_result_id": result["result_id"], "protected_experiment_verdict": result["verdict"],
        "acceptance_gates_passed": result["gates_passed"], "acceptance_gates_total": result["gates_total"],
        "failed_gates": failed_gates, "protected_open_count": 90, "retry_authorized": False,
        "claim_boundary": "The bounded Round 676 simulator experiment is validly accepted; hardware, safety, deployment, and physical-execution claims remain unauthorized.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "protected_experiment_verdict", "failed_gates", "evidence_id")}, indent=2))
    if not passed:
        print(json.dumps({"failed_checks": [name for name, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
