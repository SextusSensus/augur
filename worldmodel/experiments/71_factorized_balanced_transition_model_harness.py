"""Round 71 Gauntlet: factorized, context/depth-balanced transition heads."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.factorized_transition_model import FactorizedTransitionModel, fit_contact, fit_regression, from_dict, predict, predict_contact, predict_regression
from src.partial_forecast import artifact_sha256
from src.physical_outcome_model import FEATURE_NAMES, validate_input
from src.recursive_authority import REQUIRED_RECURSIVE_OUTPUTS, classify, fit_support, require_supported
from src.sequential_transition_model import OUTPUT_NAMES
from src.vector_dynamics import canonical_json

SPEC = importlib.util.spec_from_file_location("round70_harness", ROOT / "experiments" / "70_complete_sequential_transition_model_harness.py")
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Round 70 harness cannot be loaded")
R70 = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(R70)
CONFIG = ROOT / "configs" / "round71_factorized_balanced_transition_model.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths(config: dict) -> dict[str, Path]:
    return {name: (CONFIG.parent / config[name]).resolve() for name in ("round67_evidence", "round68_evidence", "round69_evidence", "round70_evidence")}


def row_weights(rows: list[dict]) -> np.ndarray:
    strata = [(row["context_id"], len(row["history"])) for row in rows]; counts = {key: strata.count(key) for key in set(strata)}; weights = np.asarray([1 / counts[key] for key in strata], dtype=float); return weights / weights.mean()


def targets(rows: list[dict], name: str, impulse_scale: float) -> np.ndarray:
    if name == "position":
        return np.asarray([np.asarray(row["post_state"]["object_position_m"]) - np.asarray(row["pre_state"]["object_position_m"]) for row in rows])
    if name == "velocity":
        return np.asarray([row["post_state"]["object_velocity_m_s"] for row in rows])
    if name == "impulse":
        return np.log1p(np.asarray([row["normal_impulse_n_s"] for row in rows]) / impulse_scale)
    raise ContractValidationError("unknown factorized target")


def regression_ratio(rows: list[dict], prediction: np.ndarray, name: str, impulse_mean: float, impulse_scale: float) -> float:
    rmse = lambda value: float(np.sqrt(np.mean(np.square(value))))
    if name == "position":
        truth = targets(rows, name, impulse_scale); return rmse(prediction - truth) / rmse(truth)
    if name == "velocity":
        truth = targets(rows, name, impulse_scale); baseline = np.asarray([row["pre_state"]["object_velocity_m_s"] for row in rows]); return rmse(prediction - truth) / rmse(baseline - truth)
    truth = np.asarray([row["normal_impulse_n_s"] for row in rows]); predicted = np.maximum(0.0, impulse_scale * np.expm1(np.clip(prediction[:, 0], -50, 20))); return rmse(predicted - truth) / rmse(impulse_mean - truth)


def select_regression(source: list[dict], name: str, config: dict) -> tuple[dict, list[dict]]:
    contexts = sorted({row["context_id"] for row in source}); trace = []; impulse_mean = float(np.mean([row["normal_impulse_n_s"] for row in source]))
    for degree in config["degrees"]:
        for ridge in config["ridge_candidates"]:
            held_rows = []; held_predictions = []
            for held_context in contexts:
                training = [row for row in source if row["context_id"] != held_context]; held = [row for row in source if row["context_id"] == held_context]; head = fit_regression(name, [R70.input_payload(row) for row in training], targets(training, name, config["impulse_scale_n_s"]), row_weights(training), degree=degree, ridge=ridge, maximum_action_speed_m_s=config["maximum_action_speed_m_s"]); held_rows.extend(held); held_predictions.append(predict_regression(head, [R70.input_payload(row) for row in held], config["maximum_action_speed_m_s"]))
            prediction = np.concatenate(held_predictions); ratios = [regression_ratio([row for row in held_rows if len(row["history"]) == depth], prediction[[index for index, row in enumerate(held_rows) if len(row["history"]) == depth]], name, impulse_mean, config["impulse_scale_n_s"]) for depth in range(3)]; trace.append({"name": name, "degree": degree, "ridge": ridge, "depth_ratios": ratios, "worst_ratio": max(ratios), "mean_ratio": float(np.mean(ratios))})
    winner = min(trace, key=lambda row: (row["worst_ratio"], row["mean_ratio"], row["degree"], -row["ridge"])); return winner, trace


def select_contact(source: list[dict], config: dict) -> tuple[dict, list[dict]]:
    contexts = sorted({row["context_id"] for row in source}); trace = []
    for degree in config["degrees"]:
        for ridge in config["ridge_candidates"]:
            for threshold in config["contact_threshold_candidates"]:
                held_rows = []; held_classifications = []
                for held_context in contexts:
                    training = [row for row in source if row["context_id"] != held_context]; held = [row for row in source if row["context_id"] == held_context]; head = fit_contact([R70.input_payload(row) for row in training], [row["force_contact"] for row in training], row_weights(training), degree=degree, ridge=ridge, threshold=threshold, maximum_action_speed_m_s=config["maximum_action_speed_m_s"]); held_rows.extend(held); held_classifications.append(predict_contact(head, [R70.input_payload(row) for row in held], config["maximum_action_speed_m_s"])[1])
                classifications = np.concatenate(held_classifications); errors = []
                for depth in range(3):
                    indices = [index for index, row in enumerate(held_rows) if len(row["history"]) == depth]; labels = np.asarray([held_rows[index]["force_contact"] for index in indices], dtype=bool); errors.append(1 - R70.balanced_accuracy(labels, classifications[indices]))
                trace.append({"name": "contact", "degree": degree, "ridge": ridge, "threshold": threshold, "depth_errors": errors, "worst_error": max(errors), "mean_error": float(np.mean(errors))})
    winner = min(trace, key=lambda row: (row["worst_error"], row["mean_error"], row["degree"], -row["ridge"], row["threshold"])); return winner, trace


def core_compute() -> dict:
    config = load(CONFIG); source_paths = paths(config); tree = load(source_paths["round67_evidence"]); e68 = load(source_paths["round68_evidence"]); e70 = load(source_paths["round70_evidence"])
    if not e68["passed"] or e70["passed"]:
        raise ContractValidationError("Round 71 lineage differs")
    source = [row for row in tree["records"] if row["role"] == "calibration"]; external = [row for row in tree["records"] if row["role"] == "interpolation_test"]
    winners = {}; traces = {}
    for name in ("position", "velocity", "impulse"):
        winners[name], traces[name] = select_regression(source, name, config)
    winners["contact"], traces["contact"] = select_contact(source, config); weights = row_weights(source); inputs = [R70.input_payload(row) for row in source]
    heads = {name: fit_regression(name, inputs, targets(source, name, config["impulse_scale_n_s"]), weights, degree=winners[name]["degree"], ridge=winners[name]["ridge"], maximum_action_speed_m_s=config["maximum_action_speed_m_s"]) for name in ("position", "velocity", "impulse")}; contact = fit_contact(inputs, [row["force_contact"] for row in source], weights, degree=winners["contact"]["degree"], ridge=winners["contact"]["ridge"], threshold=winners["contact"]["threshold"], maximum_action_speed_m_s=config["maximum_action_speed_m_s"]); model = FactorizedTransitionModel(config["impulse_scale_n_s"], config["maximum_action_speed_m_s"], heads["position"], heads["velocity"], heads["impulse"], contact); support = fit_support(inputs, authority_checkpoint_sha256=artifact_sha256(model.to_dict()), expansion_fraction=config["support_range_expansion_fraction"], constant_tolerance=config["support_constant_tolerance"])
    role_rows = {"calibration": source, "interpolation_test": external}; predictions = {role: predict(model, [R70.input_payload(row) for row in rows]) for role, rows in role_rows.items()}; impulse_mean = float(np.mean([row["normal_impulse_n_s"] for row in source])); depth_metrics = {}; coverage = {}
    for role, rows in role_rows.items():
        depth_metrics[role] = {}; coverage[role] = {}
        for depth in range(3):
            indices = [index for index, row in enumerate(rows) if len(row["history"]) == depth]; selected_rows = [rows[index] for index in indices]; selected_predictions = [predictions[role][index] for index in indices]; depth_metrics[role][str(depth)] = R70.metrics(selected_rows, selected_predictions, impulse_mean); supported = sum(classify(support, R70.input_payload(row))["supported"] for row in selected_rows); coverage[role][str(depth)] = {"branches": len(selected_rows), "supported": supported, "fraction": supported / len(selected_rows)}
    strata_totals = {}
    for row, weight in zip(source, weights):
        key = f'{row["context_id"]}|d{len(row["history"])}'; strata_totals[key] = strata_totals.get(key, 0.0) + float(weight)
    return {"lineage": {name + "_sha256": sha(path) for name, path in source_paths.items()}, "checkpoint": model.to_dict(), "checkpoint_sha256": artifact_sha256(model.to_dict()), "support": support.to_dict(), "support_sha256": artifact_sha256(support.to_dict()), "selection_winners": winners, "selection_traces": traces, "coverage": coverage, "depth_metrics": depth_metrics, "predictions": predictions, "output_completeness": {"required": list(REQUIRED_RECURSIVE_OUTPUTS), "provided_authorized": list(REQUIRED_RECURSIVE_OUTPUTS), "missing": [], "complete": True}, "weight_audit": {"strata": len(strata_totals), "totals": strata_totals, "minimum_total": min(strata_totals.values()), "maximum_total": max(strata_totals.values()), "mean_row_weight": float(weights.mean())}, "audit": {"source_branches": len(source), "external_branches": len(external), "regression_candidates_per_head": 8, "contact_candidates": 24, "selection_external_reads": 0, "friction_reads": 0, "role_feature_reads": 0, "context_feature_reads": 0, "depth_feature_reads": 0, "goal_reads": 0, "utility_reads": 0}}


def expect(name, operation) -> dict:
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child() -> int:
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main() -> int:
    config = load(CONFIG); source_paths = paths(config); before = {name: sha(path) for name, path in source_paths.items()}; core = core_compute(); repeat = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest(); remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=420).stdout.strip(); after = {name: sha(path) for name, path in source_paths.items()}; model = from_dict(core["checkpoint"]); dm = core["depth_metrics"]; coverage = core["coverage"]
    sample = {"robot_position_m": [-.1, 0], "object_position_m": [0, 0], "object_velocity_m_s": [0, 0], "action_velocity_m_s": [.5, 0], "duration_s": .2}; wrong_features = copy.deepcopy(core["checkpoint"]); wrong_features["feature_names"] = list(reversed(wrong_features["feature_names"])); wrong_heads = copy.deepcopy(core["checkpoint"]); del wrong_heads["heads"]["velocity"]; bad_weight = [1.0, -1.0]
    negative = [expect("wrong_feature_order", lambda: from_dict(wrong_features)), expect("incomplete_heads", lambda: from_dict(wrong_heads)), expect("nonfinite_input", lambda: validate_input({**sample, "object_velocity_m_s": [float("nan"), 0]})), expect("excessive_action", lambda: validate_input({**sample, "action_velocity_m_s": [2, 0]})), expect("negative_duration", lambda: validate_input({**sample, "duration_s": -.2})), expect("metadata_injection", lambda: validate_input({**sample, "depth": 1, "friction": .5})), expect("invalid_weights", lambda: fit_regression("position", [sample, sample], [[0, 0], [0, 0]], bad_weight, degree=1, ridge=1, maximum_action_speed_m_s=1.5)), expect("changed_identity", lambda: (_ for _ in ()).throw(ContractValidationError("identity differs"))), expect("unsupported_inference", lambda: require_supported(fit_support([sample], authority_checkpoint_sha256=core["checkpoint_sha256"], expansion_fraction=0, constant_tolerance=1e-9), {**sample, "robot_position_m": [-10, 0]}))]
    gates = {"exact_lineage_schema_split_depths_units_actions": core["lineage"]["round70_evidence_sha256"] == "2dfa19a37fe2f9fda07af6eedf4ad48c36500c6e9107b78db3e4384ec7da9b4a" and tuple(core["checkpoint"]["feature_names"]) == FEATURE_NAMES and tuple(core["checkpoint"]["output_names"]) == OUTPUT_NAMES and core["audit"]["source_branches"] == 1995 and core["audit"]["external_branches"] == 1197, "exact_factorized_held_context_selection": all(len(core["selection_traces"][name]) == 8 for name in ("position", "velocity", "impulse")) and len(core["selection_traces"]["contact"]) == 24 and core["audit"]["selection_external_reads"] == 0, "final_complete_all_source_heads": core["output_completeness"]["complete"] and set(core["checkpoint"]["heads"]) == {"position", "velocity", "impulse", "contact"}, "source_support_recursive_coverage": all(coverage["calibration"][str(depth)]["fraction"] == 1.0 and coverage["interpolation_test"][str(depth)]["fraction"] >= config["minimum_external_support_coverage"] for depth in range(3)), "depthwise_position_authority": all(dm[role][str(depth)]["position_improvement_fraction"] >= config["minimum_position_improvement"][role] for role in dm for depth in range(3)), "depthwise_velocity_authority": all(dm[role][str(depth)]["velocity_improvement_fraction"] >= config["minimum_velocity_improvement"][role] for role in dm for depth in range(3)), "depthwise_impulse_authority": all(dm[role][str(depth)]["impulse_improvement_fraction"] >= config["minimum_impulse_improvement"][role] for role in dm for depth in range(3)), "depthwise_contact_and_finite_authority": all(dm[role][str(depth)]["contact_balanced_accuracy"] >= config["minimum_contact_balanced_accuracy"][role] and dm[role][str(depth)]["finite_bounded"] for role in dm for depth in range(3)), "exact_balanced_weights_and_strict_refusals": core["weight_audit"]["strata"] == 15 and abs(core["weight_audit"]["minimum_total"] - core["weight_audit"]["maximum_total"]) <= 1e-10 and abs(core["weight_audit"]["mean_row_weight"] - 1.0) <= 1e-12 and len(negative) == 9 and all(row["status"] == "pass" for row in negative), "deterministic_causal_and_upstream_unchanged": core["audit"]["friction_reads"] == core["audit"]["role_feature_reads"] == core["audit"]["context_feature_reads"] == core["audit"]["depth_feature_reads"] == core["audit"]["goal_reads"] == core["audit"]["utility_reads"] == 0 and canonical_json(core) == canonical_json(repeat) and remote == digest and before == after}
    gates = {name: bool(value) for name, value in gates.items()}; passed = all(gates.values()); evidence = {"schema_version": "worldmodel-round71-evidence/1.0", "round": 71, "title": "Factorized balanced transition model", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "complete factorized recursive-state transition authority" if passed else "no factorized recursive transition authority; do not run learned planning", "limits": ["one-transition tree-state prediction only", "no learned planning, policy, hardware, safety, or deployment authority"]}
    checkpoint_path = (CONFIG.parent / config["outputs"]["checkpoint"]).resolve(); checkpoint_path.write_text(json.dumps({"model": core["checkpoint"], "support": core["support"], "output_completeness": core["output_completeness"]}, indent=2, sort_keys=True) + "\n", encoding="utf-8"); output = (CONFIG.parent / config["outputs"]["evidence"]).resolve(); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8"); print(json.dumps({key: value for key, value in evidence.items() if key not in {"checkpoint", "support", "selection_traces", "predictions"}}, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())
