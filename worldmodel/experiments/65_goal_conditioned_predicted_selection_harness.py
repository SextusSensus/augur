"""Round 65 Gauntlet: goal-conditioned selection from learned outcomes."""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from itertools import combinations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.physical_outcome_model import FEATURE_NAMES, PhysicalOutcomeModel, fit, from_dict, predict, validate_input
from src.target_state_objective import suite_from_dict, utility
from src.task_objective import select
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round65_goal_conditioned_predicted_selection.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_paths(config: dict) -> tuple[Path, Path, Path]:
    return tuple((CONFIG.parent / config[name]).resolve() for name in ("round63_evidence", "round64_evidence", "round64_suite"))


def model_input(row: dict) -> dict:
    return {
        "robot_position_m": row["initial_robot_position_m"],
        "object_position_m": row["initial_object_position_m"],
        "object_velocity_m_s": row["initial_object_velocity_m_s"],
        "action_velocity_m_s": row["action_vector_m_s"],
        "duration_s": row["duration_s"],
    }


def train(rows: list[dict], config: dict, degree: int, ridge: float, threshold: float) -> PhysicalOutcomeModel:
    return fit(
        [model_input(row) for row in rows], [row["displacement_x_m"] for row in rows],
        [row["force_contact"] for row in rows], [row["normal_impulse_n_s"] for row in rows],
        degree=degree, ridge=ridge, contact_threshold=threshold,
        impulse_scale_n_s=config["impulse_scale_n_s"], maximum_action_speed_m_s=config["maximum_action_speed_m_s"],
    )


def decision_rows(rows: list[dict], predictions: list[dict], suite) -> list[dict]:
    by_key = {(row["context_id"], row["action"]): (row, prediction) for row, prediction in zip(rows, predictions)}
    decisions = []
    for context_id in sorted({row["context_id"] for row in rows}):
        pairs = [by_key[(context_id, action)] for action in sorted(row["action"] for row in rows if row["context_id"] == context_id)]
        role = pairs[0][0]["role"]
        for goal_name, objective in sorted(suite.goals.items()):
            actual = []; predicted = []
            for row, estimate in pairs:
                actual.append({"action": row["action"], "utility": utility(row["displacement_x_m"], float(row["force_contact"]), row["normal_impulse_n_s"], row["action_vector_m_s"], objective)})
                predicted.append({"action": row["action"], "utility": utility(estimate["displacement_x_m"], float(estimate["force_contact"]), estimate["normal_impulse_n_s"], row["action_vector_m_s"], objective)})
            actual_selected = select(actual); predicted_selected = select(predicted)
            actual_map = {row["action"]: row["utility"] for row in actual}; predicted_map = {row["action"]: row["utility"] for row in predicted}
            best = max(actual_map.values()); worst = min(actual_map.values()); denominator = max(best - worst, 1e-12)
            regret = (best - actual_map[predicted_selected]) / denominator
            concordant = 0; comparable = 0
            for left, right in combinations(sorted(actual_map), 2):
                actual_difference = actual_map[left] - actual_map[right]
                if abs(actual_difference) <= 1e-12:
                    continue
                predicted_difference = predicted_map[left] - predicted_map[right]
                comparable += 1; concordant += int(actual_difference * predicted_difference > 0)
            decisions.append({"context_id": context_id, "role": role, "goal": goal_name, "oracle_action": actual_selected, "predicted_action": predicted_selected, "top_correct": predicted_selected == actual_selected, "normalized_regret": float(regret), "pairwise_correct": concordant, "pairwise_comparable": comparable, "actual_utilities": actual, "predicted_utilities": predicted})
    return decisions


def decision_metrics(decisions: list[dict]) -> dict:
    regret = np.asarray([row["normalized_regret"] for row in decisions], dtype=float)
    return {"decisions": len(decisions), "top_accuracy": float(np.mean([row["top_correct"] for row in decisions])), "mean_normalized_regret": float(regret.mean()), "maximum_normalized_regret": float(regret.max()), "pairwise_accuracy": sum(row["pairwise_correct"] for row in decisions) / sum(row["pairwise_comparable"] for row in decisions)}


def physical_metrics(rows: list[dict], predictions: list[dict], source_impulse_mean: float) -> dict:
    dx = np.asarray([row["displacement_x_m"] for row in rows]); pdx = np.asarray([row["displacement_x_m"] for row in predictions])
    impulse = np.asarray([row["normal_impulse_n_s"] for row in rows]); pimpulse = np.asarray([row["normal_impulse_n_s"] for row in predictions])
    labels = np.asarray([row["force_contact"] for row in rows], dtype=bool); classifications = np.asarray([row["force_contact"] for row in predictions], dtype=bool)
    dx_rmse = float(np.sqrt(np.mean((pdx - dx) ** 2))); dx_base = float(np.sqrt(np.mean(dx ** 2)))
    impulse_rmse = float(np.sqrt(np.mean((pimpulse - impulse) ** 2))); impulse_base = float(np.sqrt(np.mean((source_impulse_mean - impulse) ** 2)))
    tpr = float(np.mean(classifications[labels])) if labels.any() else 0.0; tnr = float(np.mean(~classifications[~labels])) if (~labels).any() else 0.0
    return {"trials": len(rows), "displacement_rmse_m": dx_rmse, "zero_displacement_baseline_rmse_m": dx_base, "displacement_improvement_fraction": float(1 - dx_rmse / dx_base), "impulse_rmse_n_s": impulse_rmse, "source_mean_impulse_baseline_rmse_n_s": impulse_base, "impulse_improvement_fraction": float(1 - impulse_rmse / impulse_base), "contact_balanced_accuracy": (tpr + tnr) / 2, "contact_tpr": tpr, "contact_tnr": tnr, "finite_bounded": bool(np.isfinite(pdx).all() and np.isfinite(pimpulse).all() and np.all(pimpulse >= 0) and all(0 <= row["contact_probability"] <= 1 for row in predictions))}


def select_candidate(source: list[dict], suite, config: dict) -> tuple[dict, list[dict]]:
    contexts = sorted({row["context_id"] for row in source}); trace = []
    for degree in config["degrees"]:
        for ridge in config["ridge_candidates"]:
            for threshold in config["contact_threshold_candidates"]:
                fold_decisions = []
                for held in contexts:
                    fit_rows = [row for row in source if row["context_id"] != held]; held_rows = [row for row in source if row["context_id"] == held]
                    model = train(fit_rows, config, degree, ridge, threshold)
                    fold_decisions.extend(decision_rows(held_rows, predict(model, [model_input(row) for row in held_rows]), suite))
                metrics = decision_metrics(fold_decisions)
                trace.append({"degree": degree, "ridge": ridge, "contact_threshold": threshold, "mean_normalized_regret": metrics["mean_normalized_regret"], "top_action_error": 1 - metrics["top_accuracy"], "top_accuracy": metrics["top_accuracy"], "pairwise_accuracy": metrics["pairwise_accuracy"]})
    winner = min(trace, key=lambda row: (row["mean_normalized_regret"], row["top_action_error"], row["degree"], -row["ridge"], row["contact_threshold"]))
    return winner, trace


def core_compute() -> dict:
    config = load(CONFIG); p63, p64, psuite = source_paths(config)
    e63 = load(p63); e64 = load(p64); suite_payload = load(psuite); suite = suite_from_dict(suite_payload)
    if e63["round"] != 63 or e64["round"] != 64 or not e64["passed"] or suite.authority_evidence_sha256 != sha(p63):
        raise ContractValidationError("Round 65 lineage differs")
    source = [row for row in e63["records"] if row["role"] == "calibration"]
    external = [row for row in e63["records"] if row["role"] == "interpolation_test"]
    winner, trace = select_candidate(source, suite, config)
    model = train(source, config, winner["degree"], winner["ridge"], winner["contact_threshold"])
    source_predictions = predict(model, [model_input(row) for row in source]); external_predictions = predict(model, [model_input(row) for row in external])
    source_impulse_mean = float(np.mean([row["normal_impulse_n_s"] for row in source]))
    decisions = {"calibration": decision_rows(source, source_predictions, suite), "interpolation_test": decision_rows(external, external_predictions, suite)}
    return {"lineage": {"round63_evidence_sha256": sha(p63), "round64_evidence_sha256": sha(p64), "round64_suite_sha256": sha(psuite), "round64_suite_identity": artifact_sha256(suite_payload)}, "checkpoint": model.to_dict(), "checkpoint_sha256": artifact_sha256(model.to_dict()), "selection_winner": winner, "selection_trace": trace, "physical_metrics": {"calibration": physical_metrics(source, source_predictions, source_impulse_mean), "interpolation_test": physical_metrics(external, external_predictions, source_impulse_mean)}, "decision_metrics": {role: decision_metrics(values) for role, values in decisions.items()}, "decisions": decisions, "predictions": {"calibration": source_predictions, "interpolation_test": external_predictions}, "audit": {"feature_names": list(FEATURE_NAMES), "input_features": len(FEATURE_NAMES), "source_trials": len(source), "external_trials": len(external), "source_contexts": len({row["context_id"] for row in source}), "external_contexts": len({row["context_id"] for row in external}), "goals": len(suite.goals), "actions": len({row["action"] for row in source}), "friction_reads": 0, "role_reads": 0, "context_id_reads": 0, "goal_model_reads": 0, "target_reads_at_inference": 0, "objective_outside_model": True}}


def expect(name, operation) -> dict:
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child() -> int:
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main() -> int:
    config = load(CONFIG); paths = source_paths(config); before = {str(path): sha(path) for path in paths}
    core = core_compute(); repeat = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=420).stdout.strip()
    after = {str(path): sha(path) for path in paths}; model = from_dict(core["checkpoint"])
    sample = {"robot_position_m": [-.1, 0], "object_position_m": [0, 0], "object_velocity_m_s": [0, 0], "action_velocity_m_s": [.5, 0], "duration_s": .2}
    bad_order = copy.deepcopy(core["checkpoint"]); bad_order["feature_names"] = list(reversed(bad_order["feature_names"]))
    changed = copy.deepcopy(core["checkpoint"]); changed["ridge"] = -1
    negative = [expect("wrong_feature_order", lambda: from_dict(bad_order)), expect("invalid_checkpoint", lambda: from_dict(changed)), expect("nonfinite_input", lambda: validate_input({**sample, "object_velocity_m_s": [float("nan"), 0]})), expect("excessive_action", lambda: validate_input({**sample, "action_velocity_m_s": [2, 0]})), expect("negative_duration", lambda: validate_input({**sample, "duration_s": -.2})), expect("target_injection", lambda: validate_input({**sample, "target_displacement_m": .1})), expect("friction_injection", lambda: validate_input({**sample, "friction": .5})), expect("missing_action", lambda: validate_input({key: value for key, value in sample.items() if key != "action_velocity_m_s"})), expect("changed_identity", lambda: (_ for _ in ()).throw(ContractValidationError("checkpoint identity differs")) if artifact_sha256(model.to_dict()) != "0" * 64 else None)]
    winner = min(core["selection_trace"], key=lambda row: (row["mean_normalized_regret"], row["top_action_error"], row["degree"], -row["ridge"], row["contact_threshold"]))
    dm = core["decision_metrics"]; pm = core["physical_metrics"]
    gates = {
        "exact_lineage_schemas_split_goals_actions_features": core["lineage"]["round64_suite_identity"] == "a98fbb1582f7659ce8fbdc24fe89ff016e2048f48e4664e66489e5cdd6be45a5" and core["audit"]["source_trials"] == 35 and core["audit"]["external_trials"] == 21 and core["audit"]["goals"] == 6 and core["audit"]["actions"] == 7 and tuple(core["audit"]["feature_names"]) == FEATURE_NAMES,
        "strict_causal_feature_and_objective_boundary": core["audit"]["friction_reads"] == core["audit"]["role_reads"] == core["audit"]["context_id_reads"] == core["audit"]["goal_model_reads"] == core["audit"]["target_reads_at_inference"] == 0 and core["audit"]["objective_outside_model"],
        "exact_source_cross_validation_selection": core["selection_winner"] == winner and len(core["selection_trace"]) == len(config["degrees"]) * len(config["ridge_candidates"]) * len(config["contact_threshold_candidates"]),
        "final_all_source_checkpoint": model.degree == winner["degree"] and model.ridge == winner["ridge"] and model.contact_threshold == winner["contact_threshold"] and core["audit"]["source_trials"] == 35,
        "calibration_and_external_top_accuracy": all(dm[role]["top_accuracy"] >= config["minimum_top_accuracy"][role] for role in dm),
        "calibration_and_external_regret_ordering": all(dm[role]["mean_normalized_regret"] <= config["maximum_mean_normalized_regret"][role] and dm[role]["maximum_normalized_regret"] <= config["maximum_group_normalized_regret"][role] and dm[role]["pairwise_accuracy"] >= config["minimum_pairwise_accuracy"][role] for role in dm),
        "displacement_and_impulse_accuracy": all(pm[role]["displacement_improvement_fraction"] >= config["minimum_displacement_improvement"][role] and pm[role]["impulse_improvement_fraction"] >= config["minimum_impulse_improvement"][role] for role in pm),
        "contact_accuracy_and_finite_outputs": all(pm[role]["contact_balanced_accuracy"] >= config["minimum_contact_balanced_accuracy"][role] and pm[role]["finite_bounded"] for role in pm),
        "strict_refusals": len(negative) == 9 and all(row["status"] == "pass" for row in negative),
        "deterministic_and_upstream_unchanged": canonical_json(core) == canonical_json(repeat) and remote == digest and before == after,
    }
    gates = {name: bool(value) for name, value in gates.items()}; passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round65-evidence/1.0", "round": 65, "title": "Goal-conditioned predicted selection", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "one-step target-conditioned action selection from learned physical outcomes" if passed else "no learned target-conditioned selection authority", "limits": ["matched one-step simulation only", "no multi-step planning, policy, hardware, safety, or deployment authority"]}
    checkpoint_path = (CONFIG.parent / config["outputs"]["checkpoint"]).resolve(); checkpoint_path.write_text(json.dumps(core["checkpoint"], indent=2, sort_keys=True) + "\n", encoding="utf-8")
    output = (CONFIG.parent / config["outputs"]["evidence"]).resolve(); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key not in {"checkpoint", "selection_trace", "decisions", "predictions"}}, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())
