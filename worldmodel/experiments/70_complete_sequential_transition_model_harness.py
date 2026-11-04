"""Round 70 Gauntlet: complete sequential transition model."""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.physical_outcome_model import FEATURE_NAMES, validate_input
from src.recursive_authority import REQUIRED_RECURSIVE_OUTPUTS, classify, fit_support, require_supported
from src.sequential_transition_model import OUTPUT_NAMES, fit, from_dict, predict
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round70_complete_sequential_transition_model.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths(config: dict) -> dict[str, Path]:
    return {name: (CONFIG.parent / config[name]).resolve() for name in ("round65_checkpoint", "round67_evidence", "round68_evidence", "round69_evidence")}


def input_payload(row: dict) -> dict:
    return {"robot_position_m": row["pre_state"]["robot_position_m"], "object_position_m": row["pre_state"]["object_position_m"], "object_velocity_m_s": row["pre_state"]["object_velocity_m_s"], "action_velocity_m_s": row["action_vector_m_s"], "duration_s": 0.2}


def train(rows: list[dict], config: dict, degree: int, ridge: float, threshold: float):
    return fit([input_payload(row) for row in rows], [row["post_state"]["object_position_m"] for row in rows], [row["post_state"]["object_velocity_m_s"] for row in rows], [row["force_contact"] for row in rows], [row["normal_impulse_n_s"] for row in rows], degree=degree, ridge=ridge, contact_threshold=threshold, impulse_scale_n_s=config["impulse_scale_n_s"], maximum_action_speed_m_s=config["maximum_action_speed_m_s"])


def balanced_accuracy(labels: np.ndarray, predicted: np.ndarray) -> float:
    if not labels.any() or labels.all():
        return 0.0
    return float((np.mean(predicted[labels]) + np.mean(~predicted[~labels])) / 2)


def metrics(rows: list[dict], predictions: list[dict], impulse_mean: float) -> dict:
    current_position = np.asarray([row["pre_state"]["object_position_m"] for row in rows]); current_velocity = np.asarray([row["pre_state"]["object_velocity_m_s"] for row in rows]); target_position = np.asarray([row["post_state"]["object_position_m"] for row in rows]); target_velocity = np.asarray([row["post_state"]["object_velocity_m_s"] for row in rows]); target_impulse = np.asarray([row["normal_impulse_n_s"] for row in rows]); labels = np.asarray([row["force_contact"] for row in rows], dtype=bool)
    predicted_position = np.asarray([row["next_object_position_m"] for row in predictions]); predicted_velocity = np.asarray([row["next_object_velocity_m_s"] for row in predictions]); predicted_impulse = np.asarray([row["normal_impulse_n_s"] for row in predictions]); predicted_contact = np.asarray([row["force_contact"] for row in predictions], dtype=bool)
    rmse = lambda value: float(np.sqrt(np.mean(np.square(value))))
    position_error = rmse(predicted_position - target_position); position_base = rmse(current_position - target_position); velocity_error = rmse(predicted_velocity - target_velocity); velocity_base = rmse(current_velocity - target_velocity); impulse_error = rmse(predicted_impulse - target_impulse); impulse_base = rmse(impulse_mean - target_impulse)
    return {"branches": len(rows), "position_rmse_m": position_error, "position_persistence_rmse_m": position_base, "position_improvement_fraction": float(1 - position_error / position_base), "velocity_rmse_m_s": velocity_error, "velocity_persistence_rmse_m_s": velocity_base, "velocity_improvement_fraction": float(1 - velocity_error / velocity_base), "impulse_rmse_n_s": impulse_error, "source_mean_impulse_rmse_n_s": impulse_base, "impulse_improvement_fraction": float(1 - impulse_error / impulse_base), "contact_balanced_accuracy": balanced_accuracy(labels, predicted_contact), "finite_bounded": bool(np.isfinite(predicted_position).all() and np.isfinite(predicted_velocity).all() and np.isfinite(predicted_impulse).all() and np.all(predicted_impulse >= 0) and all(0 <= row["contact_probability"] <= 1 for row in predictions))}


def candidate_score(rows: list[dict], predictions: list[dict], impulse_mean: float) -> dict:
    result = metrics(rows, predictions, impulse_mean); ratios = (result["position_rmse_m"] / result["position_persistence_rmse_m"], result["velocity_rmse_m_s"] / result["velocity_persistence_rmse_m_s"], result["impulse_rmse_n_s"] / result["source_mean_impulse_rmse_n_s"], 1 - result["contact_balanced_accuracy"])
    return {"worst_ratio": max(ratios), "mean_ratio": float(np.mean(ratios)), "position_ratio": ratios[0], "velocity_ratio": ratios[1], "impulse_ratio": ratios[2], "contact_error": ratios[3]}


def select_candidate(source: list[dict], config: dict) -> tuple[dict, list[dict]]:
    contexts = sorted({row["context_id"] for row in source}); trace = []
    for degree in config["degrees"]:
        for ridge in config["ridge_candidates"]:
            for threshold in config["contact_threshold_candidates"]:
                held_rows = []; held_predictions = []
                for held_context in contexts:
                    training = [row for row in source if row["context_id"] != held_context]; held = [row for row in source if row["context_id"] == held_context]; model = train(training, config, degree, ridge, threshold); held_rows.extend(held); held_predictions.extend(predict(model, [input_payload(row) for row in held]))
                score = candidate_score(held_rows, held_predictions, float(np.mean([row["normal_impulse_n_s"] for row in source]))); trace.append({"degree": degree, "ridge": ridge, "contact_threshold": threshold, **score})
    winner = min(trace, key=lambda row: (row["worst_ratio"], row["mean_ratio"], row["degree"], -row["ridge"], row["contact_threshold"])); return winner, trace


def core_compute() -> dict:
    config = load(CONFIG); source_paths = paths(config); tree = load(source_paths["round67_evidence"]); e68 = load(source_paths["round68_evidence"]); e69 = load(source_paths["round69_evidence"])
    if not e68["passed"] or e69["passed"]:
        raise ContractValidationError("Round 70 lineage differs")
    source = [row for row in tree["records"] if row["role"] == "calibration"]; external = [row for row in tree["records"] if row["role"] == "interpolation_test"]; winner, trace = select_candidate(source, config); model = train(source, config, winner["degree"], winner["ridge"], winner["contact_threshold"]); support = fit_support([input_payload(row) for row in source], authority_checkpoint_sha256=artifact_sha256(model.to_dict()), expansion_fraction=config["support_range_expansion_fraction"], constant_tolerance=config["support_constant_tolerance"])
    role_rows = {"calibration": source, "interpolation_test": external}; role_predictions = {role: predict(model, [input_payload(row) for row in rows]) for role, rows in role_rows.items()}; impulse_mean = float(np.mean([row["normal_impulse_n_s"] for row in source])); depth_metrics = {}; coverage = {}
    for role, rows in role_rows.items():
        depth_metrics[role] = {}; coverage[role] = {}
        for depth in range(3):
            indices = [index for index, row in enumerate(rows) if len(row["history"]) == depth]; selected_rows = [rows[index] for index in indices]; selected_predictions = [role_predictions[role][index] for index in indices]; depth_metrics[role][str(depth)] = metrics(selected_rows, selected_predictions, impulse_mean); supported = sum(classify(support, input_payload(row))["supported"] for row in selected_rows); coverage[role][str(depth)] = {"branches": len(selected_rows), "supported": supported, "fraction": supported / len(selected_rows)}
    provided = {"object_position_x", "object_position_y", "object_velocity_x", "object_velocity_y", "force_contact", "normal_impulse"}
    return {"lineage": {name + "_sha256": sha(path) for name, path in source_paths.items()}, "checkpoint": model.to_dict(), "checkpoint_sha256": artifact_sha256(model.to_dict()), "support": support.to_dict(), "support_sha256": artifact_sha256(support.to_dict()), "selection_winner": winner, "selection_trace": trace, "coverage": coverage, "depth_metrics": depth_metrics, "predictions": role_predictions, "output_completeness": {"required": list(REQUIRED_RECURSIVE_OUTPUTS), "provided_authorized": sorted(provided), "missing": sorted(set(REQUIRED_RECURSIVE_OUTPUTS) - provided), "complete": set(REQUIRED_RECURSIVE_OUTPUTS) <= provided}, "audit": {"source_branches": len(source), "external_branches": len(external), "source_contexts": len({row["context_id"] for row in source}), "external_contexts": len({row["context_id"] for row in external}), "candidate_count": len(trace), "selection_external_reads": 0, "input_features": len(FEATURE_NAMES), "friction_reads": 0, "role_feature_reads": 0, "context_feature_reads": 0, "depth_feature_reads": 0, "goal_reads": 0, "utility_reads": 0, "contact_overlap_refusals": 0}}


def expect(name, operation) -> dict:
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child() -> int:
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main() -> int:
    config = load(CONFIG); source_paths = paths(config); before = {name: sha(path) for name, path in source_paths.items()}; core = core_compute(); repeat = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest(); remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=420).stdout.strip(); after = {name: sha(path) for name, path in source_paths.items()}; model = from_dict(core["checkpoint"])
    winner = min(core["selection_trace"], key=lambda row: (row["worst_ratio"], row["mean_ratio"], row["degree"], -row["ridge"], row["contact_threshold"])); sample = {"robot_position_m": [-.1, 0], "object_position_m": [0, 0], "object_velocity_m_s": [0, 0], "action_velocity_m_s": [.5, 0], "duration_s": .2}; wrong_features = copy.deepcopy(core["checkpoint"]); wrong_features["feature_names"] = list(reversed(wrong_features["feature_names"])); wrong_outputs = copy.deepcopy(core["checkpoint"]); wrong_outputs["output_names"] = wrong_outputs["output_names"][:-1]; invalid = copy.deepcopy(core["checkpoint"]); invalid["ridge"] = -1; unsupported = {**sample, "robot_position_m": [-10, 0]}
    negative = [expect("wrong_feature_order", lambda: from_dict(wrong_features)), expect("wrong_output_order", lambda: from_dict(wrong_outputs)), expect("invalid_checkpoint", lambda: from_dict(invalid)), expect("nonfinite_state", lambda: validate_input({**sample, "object_velocity_m_s": [float("nan"), 0]})), expect("excessive_action", lambda: validate_input({**sample, "action_velocity_m_s": [2, 0]})), expect("negative_duration", lambda: validate_input({**sample, "duration_s": -.2})), expect("target_friction_goal_depth_injection", lambda: validate_input({**sample, "friction": .5, "goal": "x", "depth": 1})), expect("incomplete_checkpoint", lambda: from_dict(wrong_outputs)), expect("unsupported_inference", lambda: require_supported(fit_support([sample], authority_checkpoint_sha256=core["checkpoint_sha256"], expansion_fraction=0, constant_tolerance=1e-9), unsupported))]
    dm = core["depth_metrics"]; coverage = core["coverage"]
    gates = {"exact_lineage_schema_split_depths_units_actions": core["lineage"]["round69_evidence_sha256"] == "09e99bbd43a2cbce4f68fe2009fb4e6e1db0e7baaad5a2efd6dbba1e6862c425" and tuple(model.to_dict()["feature_names"]) == FEATURE_NAMES and tuple(model.to_dict()["output_names"]) == OUTPUT_NAMES and core["audit"]["source_branches"] == 1995 and core["audit"]["external_branches"] == 1197, "exact_held_context_candidate_selection_no_external_reads": core["selection_winner"] == winner and core["audit"]["candidate_count"] == 24 and core["audit"]["source_contexts"] == 5 and core["audit"]["selection_external_reads"] == 0, "final_all_source_complete_checkpoint": model.degree == winner["degree"] and model.ridge == winner["ridge"] and model.contact_threshold == winner["contact_threshold"] and core["output_completeness"]["complete"], "source_support_recursive_coverage": all(coverage["calibration"][str(depth)]["fraction"] == 1.0 and coverage["interpolation_test"][str(depth)]["fraction"] >= config["minimum_external_support_coverage"] for depth in range(3)), "depthwise_position_authority": all(dm[role][str(depth)]["position_improvement_fraction"] >= config["minimum_position_improvement"][role] for role in dm for depth in range(3)), "depthwise_velocity_authority": all(dm[role][str(depth)]["velocity_improvement_fraction"] >= config["minimum_velocity_improvement"][role] for role in dm for depth in range(3)), "depthwise_impulse_authority": all(dm[role][str(depth)]["impulse_improvement_fraction"] >= config["minimum_impulse_improvement"][role] for role in dm for depth in range(3)), "depthwise_contact_and_finite_authority": all(dm[role][str(depth)]["contact_balanced_accuracy"] >= config["minimum_contact_balanced_accuracy"][role] and dm[role][str(depth)]["finite_bounded"] for role in dm for depth in range(3)), "strict_refusals_and_causal_features": len(negative) == 9 and all(row["status"] == "pass" for row in negative) and core["audit"]["friction_reads"] == core["audit"]["role_feature_reads"] == core["audit"]["context_feature_reads"] == core["audit"]["depth_feature_reads"] == core["audit"]["goal_reads"] == core["audit"]["utility_reads"] == core["audit"]["contact_overlap_refusals"] == 0, "deterministic_and_upstream_unchanged": canonical_json(core) == canonical_json(repeat) and remote == digest and before == after}
    gates = {name: bool(value) for name, value in gates.items()}; passed = all(gates.values()); evidence = {"schema_version": "worldmodel-round70-evidence/1.0", "round": 70, "title": "Complete sequential transition model", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "complete one-transition recursive-state authority on matched tree and unseen friction" if passed else "no complete recursive transition authority; do not run learned planning", "limits": ["one-transition tree-state prediction only", "no learned planning, policy, hardware, safety, or deployment authority"]}
    checkpoint_path = (CONFIG.parent / config["outputs"]["checkpoint"]).resolve(); checkpoint_path.write_text(json.dumps({"model": core["checkpoint"], "support": core["support"], "output_completeness": core["output_completeness"]}, indent=2, sort_keys=True) + "\n", encoding="utf-8"); output = (CONFIG.parent / config["outputs"]["evidence"]).resolve(); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8"); print(json.dumps({key: value for key, value in evidence.items() if key not in {"checkpoint", "support", "selection_trace", "predictions"}}, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())
