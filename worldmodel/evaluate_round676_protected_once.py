from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np
import torch

from evaluate_round675_protected_once import (
    aggregate_horizon,
    array_commitment,
    calibrated_interval_rows,
    finite_tree,
    mean,
    physics_composite,
    wilson_lower,
)
from src.round675_evaluator import (
    TASK_ORDER,
    action_identification,
    aggregate_episode_rows,
    episode_rollout_metrics,
    load_model,
    load_normalization,
    load_role_episode,
    one_step_probabilistic_metrics,
    sha256_file,
)


ROOT = Path(__file__).resolve().parent
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
MODEL_POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
CALIBRATION_PATH = ROOT / "build-round676-evaluation" / "calibration-result.json"
CALIBRATION_VERIFY_PATH = ROOT / "build-round676-evaluation" / "calibration-result-verification.json"
DECISION_RULE_PATH = ROOT / "build-round676-evaluation" / "decision-rule-seal.json"
DECISION_RULE_VERIFY_PATH = ROOT / "build-round676-evaluation" / "decision-rule-verification.json"
AUTH_PATH = ROOT / "build-round676-evaluation" / "protected-authorization.json"
RECEIPT_PATH = ROOT / "build-round676-evaluation" / "protected-consumption-receipt.json"
OUTPUT_PATH = ROOT / "build-round676-evaluation" / "protected-result.json"


class ProtectedEvaluationError(RuntimeError):
    pass


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def consume_authorization(authorization: dict) -> dict:
    if RECEIPT_PATH.exists() or OUTPUT_PATH.exists():
        raise ProtectedEvaluationError("zero-retry protected evaluation was already consumed")
    if authorization.get("authorized") is not True or authorization.get("consumed") is not False:
        raise ProtectedEvaluationError("protected authorization is not open")
    receipt = {
        "schema_version": 1,
        "round": 676,
        "gate": "protected_consumption_receipt",
        "authorization_id": authorization["authorization_id"],
        "consumed": True,
        "consumed_before_hdf5_group_open": True,
        "retry_authorized": False,
        "protected_result_present_at_consumption": False,
        "protected_open_count_at_consumption": 0,
    }
    receipt["receipt_id"] = canonical(receipt)
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def main() -> None:
    authorization = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    calibration_verify = json.loads(CALIBRATION_VERIFY_PATH.read_text(encoding="utf-8"))
    decision_rule = json.loads(DECISION_RULE_PATH.read_text(encoding="utf-8"))
    decision_verify = json.loads(DECISION_RULE_VERIFY_PATH.read_text(encoding="utf-8"))
    model_policy = json.loads(MODEL_POLICY_PATH.read_text(encoding="utf-8"))
    if authorization["runner_sha256"] != sha256_file(Path(__file__)) or authorization["protocol_sha256"] != sha256_file(PROTOCOL_PATH):
        raise ProtectedEvaluationError("authorized runner or protocol differs")
    if authorization["custody_id"] != custody["custody_id"]:
        raise ProtectedEvaluationError("authorized custody differs")
    if authorization["calibration_id"] != calibration["calibration_id"] or authorization["calibration_verification_evidence_id"] != calibration_verify["evidence_id"] or not calibration_verify["passed"]:
        raise ProtectedEvaluationError("authorized calibration differs")
    if authorization["decision_rule_id"] != decision_rule["decision_rule_id"] or authorization["decision_rule_verification_evidence_id"] != decision_verify["evidence_id"] or not decision_verify["passed"]:
        raise ProtectedEvaluationError("authorized decision rule differs")
    receipt = consume_authorization(authorization)
    torch.manual_seed(676920)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(676920)
    torch.use_deterministic_algorithms(True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    normalization = load_normalization(ROOT, custody, device)
    all_models = {row["run_id"]: load_model(ROOT, custody, row["run_id"], model_policy["configuration"], device) for row in custody["models"]}
    primary = [all_models[run_id] for run_id in protocol["primary_ensemble"]]
    base_no_ranking = [all_models[protocol["ablations"]["base_no_ranking"]]]
    state_only = [all_models[protocol["ablations"]["state_only"]]]
    one_step_only = [all_models[protocol["ablations"]["one_step_only"]]]
    no_physics = [all_models[protocol["ablations"]["no_physics"]]]
    permuted_action = [all_models[protocol["ablations"]["permuted_action"]]]
    specialists = {task: [all_models[run_id]] for task, run_id in protocol["specialists"].items()}
    stride = int(protocol["rollout"]["one_step_probabilistic_stride"])
    horizons = tuple(protocol["rollout"]["horizons"])
    commitments, within_rows, stress_rows, decision_rows = [], [], [], []
    role_order = ["within_domain_test", "stress_test", "decision_test"]
    for role in role_order:
        for task_index, task in enumerate(TASK_ORDER):
            for episode_id in custody["role_episode_ids"][task][role]:
                episode = load_role_episode(ROOT, custody, task, role, episode_id)
                commitments.append({"role": role, "task": task, "episode_id": episode_id, "arrays": {name: array_commitment(value) for name, value in episode.items()}})
                if role == "within_domain_test":
                    with torch.inference_mode():
                        primary_rollout = episode_rollout_metrics(primary, episode, task_index, horizons, protocol["rollout"]["start_stride"], normalization, device)
                        raw_probabilistic = one_step_probabilistic_metrics(primary, episode, task_index, stride, normalization, device)
                        calibrated = calibrated_interval_rows(primary, episode, task_index, stride, calibration["variance_temperature"][task], normalization, device)
                        base_rollout = episode_rollout_metrics(base_no_ranking, episode, task_index, (1,), protocol["rollout"]["start_stride"], normalization, device)
                        state_rollout = episode_rollout_metrics(state_only, episode, task_index, (1,), protocol["rollout"]["start_stride"], normalization, device)
                        permuted_rollout = episode_rollout_metrics(permuted_action, episode, task_index, (1,), protocol["rollout"]["start_stride"], normalization, device)
                        one_step_rollout = episode_rollout_metrics(one_step_only, episode, task_index, (8,), protocol["rollout"]["start_stride"], normalization, device)
                        no_physics_rollout = episode_rollout_metrics(no_physics, episode, task_index, (1,), protocol["rollout"]["start_stride"], normalization, device)
                        specialist_rollout = episode_rollout_metrics(specialists[task], episode, task_index, (8,), protocol["rollout"]["start_stride"], normalization, device)
                    within_rows.append({
                        "role": role, "task": task, "episode_id": episode_id,
                        "primary": {str(horizon): aggregate_horizon(primary_rollout, horizon) for horizon in horizons},
                        "raw_probabilistic": aggregate_episode_rows(raw_probabilistic),
                        "calibrated_interval": aggregate_episode_rows(calibrated),
                        "base_no_ranking_h1": aggregate_horizon(base_rollout, 1),
                        "state_only_h1": aggregate_horizon(state_rollout, 1),
                        "permuted_action_h1": aggregate_horizon(permuted_rollout, 1),
                        "one_step_only_h8": aggregate_horizon(one_step_rollout, 8),
                        "no_physics_h1": aggregate_horizon(no_physics_rollout, 1),
                        "specialist_h8": aggregate_horizon(specialist_rollout, 8),
                    })
                elif role == "stress_test":
                    with torch.inference_mode():
                        rollout = episode_rollout_metrics(primary, episode, task_index, horizons, protocol["rollout"]["start_stride"], normalization, device)
                    stress_rows.append({"role": role, "task": task, "episode_id": episode_id, "primary": {str(horizon): aggregate_horizon(rollout, horizon) for horizon in horizons}})
                else:
                    with torch.inference_mode():
                        ranked_action = action_identification(primary, episode, task_index, protocol["action_identification"]["candidate_count"], protocol["action_identification"]["stride"], normalization, device)
                        base_action = action_identification(base_no_ranking, episode, task_index, protocol["action_identification"]["candidate_count"], protocol["action_identification"]["stride"], normalization, device)
                    decision_rows.append({"role": role, "task": task, "episode_id": episode_id, **ranked_action, "base_no_ranking": base_action})
    thresholds = calibration["rollout_conformal_thresholds"]
    conformal_hits = [row["primary"][horizon]["normalized_rmse"] <= thresholds[row["task"]][horizon] for row in within_rows for horizon in [str(value) for value in horizons]]
    primary_h1 = [row["primary"]["1"]["normalized_rmse"] for row in within_rows]
    persistence_h1 = [row["primary"]["1"]["persistence_normalized_rmse"] for row in within_rows]
    base_h1 = [row["base_no_ranking_h1"]["normalized_rmse"] for row in within_rows]
    state_h1 = [row["state_only_h1"]["normalized_rmse"] for row in within_rows]
    permuted_h1 = [row["permuted_action_h1"]["normalized_rmse"] for row in within_rows]
    primary_h8 = [row["primary"]["8"]["normalized_rmse"] for row in within_rows]
    one_step_h8 = [row["one_step_only_h8"]["normalized_rmse"] for row in within_rows]
    shared_specialist_ratios = {task: mean([row["primary"]["8"]["normalized_rmse"] for row in within_rows if row["task"] == task]) / mean([row["specialist_h8"]["normalized_rmse"] for row in within_rows if row["task"] == task]) for task in TASK_ORDER}
    decision_correct = sum(row["correct"] for row in decision_rows)
    decision_total = sum(row["total"] for row in decision_rows)
    decision_advantage = sum(row["mean_true_advantage"] * row["total"] for row in decision_rows) / decision_total
    base_correct = sum(row["base_no_ranking"]["correct"] for row in decision_rows)
    base_total = sum(row["base_no_ranking"]["total"] for row in decision_rows)
    base_advantage = sum(row["base_no_ranking"]["mean_true_advantage"] * row["base_no_ranking"]["total"] for row in decision_rows) / base_total
    statistics = {
        "within_episode_conformal_coverage": mean([float(value) for value in conformal_hits]),
        "one_step_primary_vs_persistence_ratio": mean(primary_h1) / mean(persistence_h1),
        "one_step_primary_vs_state_only_ratio": mean(primary_h1) / mean(state_h1),
        "one_step_primary_vs_permuted_action_ratio": mean(primary_h1) / mean(permuted_h1),
        "horizon8_primary_vs_one_step_only_ratio": mean(primary_h8) / mean(one_step_h8),
        "physics_composite_primary_vs_no_physics_ratio": mean([physics_composite(row["primary"]["1"]) for row in within_rows]) / mean([physics_composite(row["no_physics_h1"]) for row in within_rows]),
        "shared_vs_specialist_horizon8_ratio_each_task": shared_specialist_ratios,
        "calibrated_interval_coverage": mean([row["calibrated_interval"]["coverage_90"] for row in within_rows]),
        "calibrated_interval_width_normalized": mean([row["calibrated_interval"]["interval_width_normalized"] for row in within_rows]),
        "stress_designated_median_vs_within_ratio": float(np.median([row["primary"]["8"]["normalized_rmse"] for row in stress_rows])) / float(np.median(primary_h8)),
        "action_identification_correct": decision_correct,
        "action_identification_total": decision_total,
        "action_identification_accuracy": decision_correct / decision_total,
        "action_identification_wilson_lower": wilson_lower(decision_correct, decision_total),
        "action_identification_mean_true_advantage": decision_advantage,
    }
    attribution = {
        "ranked_primary_vs_base_no_ranking_one_step_ratio": mean(primary_h1) / mean(base_h1),
        "ranked_action_accuracy_minus_base_no_ranking": decision_correct / decision_total - base_correct / base_total,
        "ranked_action_mean_true_advantage_minus_base_no_ranking": decision_advantage - base_advantage,
        "base_no_ranking_action_accuracy": base_correct / base_total,
        "base_no_ranking_action_mean_true_advantage": base_advantage,
    }
    limits = protocol["acceptance"]
    gates = {
        "all_outputs_finite": finite_tree({"within": within_rows, "stress": stress_rows, "decision": decision_rows, "statistics": statistics, "attribution": attribution}),
        "within_episode_conformal_coverage": statistics["within_episode_conformal_coverage"] >= limits["within_episode_conformal_coverage_min"],
        "one_step_primary_vs_persistence": statistics["one_step_primary_vs_persistence_ratio"] <= limits["one_step_primary_vs_persistence_ratio_max"],
        "one_step_primary_vs_state_only": statistics["one_step_primary_vs_state_only_ratio"] <= limits["one_step_primary_vs_state_only_ratio_max"],
        "one_step_primary_vs_permuted_action": statistics["one_step_primary_vs_permuted_action_ratio"] <= limits["one_step_primary_vs_permuted_action_ratio_max"],
        "horizon8_primary_vs_one_step_only": statistics["horizon8_primary_vs_one_step_only_ratio"] <= limits["horizon8_primary_vs_one_step_only_ratio_max"],
        "physics_composite_primary_vs_no_physics": statistics["physics_composite_primary_vs_no_physics_ratio"] <= limits["physics_composite_primary_vs_no_physics_ratio_max"],
        "shared_vs_specialist_horizon8_each_task": all(value <= limits["shared_vs_specialist_horizon8_ratio_max_each_task"] for value in shared_specialist_ratios.values()),
        "calibrated_interval_coverage": limits["calibrated_interval_coverage_min"] <= statistics["calibrated_interval_coverage"] <= limits["calibrated_interval_coverage_max"],
        "stress_designated_median_vs_within": statistics["stress_designated_median_vs_within_ratio"] <= limits["stress_designated_median_vs_within_ratio_max"],
        "action_identification_wilson_lower": statistics["action_identification_wilson_lower"] > protocol["action_identification"]["chance_rate"],
        "action_identification_mean_true_advantage": statistics["action_identification_mean_true_advantage"] > 0.0,
    }
    verdict_passed = all(gates.values())
    result = {
        "schema_version": 1, "round": 676, "gate": "zero_retry_protected_evaluation_and_atomic_verdict",
        "passed": verdict_passed, "verdict": "accepted" if verdict_passed else "rejected",
        "authorization_id": authorization["authorization_id"], "receipt_id": receipt["receipt_id"],
        "custody_id": custody["custody_id"], "calibration_id": calibration["calibration_id"], "decision_rule_id": decision_rule["decision_rule_id"],
        "protocol_sha256": sha256_file(PROTOCOL_PATH), "runner_sha256": sha256_file(Path(__file__)), "device": str(device),
        "role_execution_order": role_order, "protected_episode_count": len(commitments), "episode_commitments": commitments,
        "within_domain_episode_results": within_rows, "stress_episode_results": stress_rows, "decision_episode_results": decision_rows,
        "statistics": statistics, "attribution_diagnostics": attribution, "acceptance_gates": gates,
        "gates_passed": sum(gates.values()), "gates_total": len(gates), "conjunctive_verdict": True,
        "model_or_checkpoint_selection_performed": False, "threshold_refit_performed": False, "retry_authorized": False,
        "maximum_positive_claim_if_accepted": protocol["maximum_positive_claim_if_all_gates_pass"], "claims_forbidden": protocol["claims_forbidden"],
        "claim_boundary": "Bounded same-simulator protected verdict only; it grants no hardware competence, safety validation, deployment approval, or physical execution authority.",
    }
    result["result_id"] = canonical(result)
    OUTPUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("passed", "verdict", "protected_episode_count", "gates_passed", "gates_total", "statistics", "attribution_diagnostics", "result_id")}, indent=2))


if __name__ == "__main__":
    main()
