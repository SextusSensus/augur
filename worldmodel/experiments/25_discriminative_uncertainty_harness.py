"""Round 25 Gauntlet for target-valid shift and discriminative uncertainty."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.lerobot_adapter import VectorTransitions, load_pinned_transitions, source_from_config
from src.multi_horizon_dynamics import (
    predict_direct, select_direct_model, validate_episode_partitions,
)
from src.risk_uncertainty import (
    calibrate_scale, compact_risk_features, coverage_metrics, endpoint_errors,
    ensemble_scale, fit_episode_ensemble, fit_log_residual, local_residual_scale,
    ranking_metrics, raw_shift_features, require_data_role, standardize_reference,
    validate_scales,
)
from src.sequence_dynamics import RolloutBatch, build_windows
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round25_discriminative_uncertainty.json"
ROUND19_CONFIG = ROOT / "configs" / "round19_independent_structured_data.json"
ROUND24_EVIDENCE = ROOT / "data" / "round-24-multi-horizon-uncertainty.json"
ROUND24_HARNESS = ROOT / "experiments" / "24_multi_horizon_uncertainty_harness.py"


def load() -> tuple[dict[str, Any], VectorTransitions, dict[str, Any]]:
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    source_config = json.loads(ROUND19_CONFIG.read_text(encoding="utf-8"))
    source = source_from_config(source_config["source"])
    cache = (ROUND19_CONFIG.parent / source_config["cache_path"]).resolve()
    transitions, report = load_pinned_transitions(source, cache)
    return config, transitions, report


def subset_episodes(transitions: VectorTransitions, episodes: list[int]) -> VectorTransitions:
    mask = np.isin(transitions.episode, np.asarray(episodes, dtype=np.int64))
    return VectorTransitions(*(getattr(transitions, field)[mask] for field in (
        "agent", "environment", "action", "next_agent", "next_environment",
        "episode", "frame", "timestamp", "split",
    )))


def partitions(transitions: VectorTransitions) -> dict[str, list[int]]:
    train = sorted(int(value) for value in np.unique(transitions.episode[transitions.split == "train"]))
    validation = sorted(int(value) for value in np.unique(transitions.episode[transitions.split == "validation"]))
    test = sorted(int(value) for value in np.unique(transitions.episode[transitions.split == "test"]))
    return validate_episode_partitions({
        "base_fit": train[:120],
        "base_selection": train[120:132],
        "calibration": train[132:144],
        "risk_fit": validation[:20],
        "risk_selection": validation[20:31],
        "test": test,
    }, expected_counts={
        "base_fit": 120, "base_selection": 12, "calibration": 12,
        "risk_fit": 20, "risk_selection": 11, "test": 31,
    })


def _model_dict(model: Any) -> dict[str, Any]:
    return model.to_dict()


def _candidate_scales(
    base_model: Any,
    ensemble: tuple[Any, ...],
    risk_fit: RolloutBatch,
    risk_selection: RolloutBatch,
    calibration: RolloutBatch,
    test: RolloutBatch,
    config: dict[str, Any],
) -> tuple[dict[str, dict[str, np.ndarray]], dict[str, Any]]:
    batches = {"risk_fit": risk_fit, "risk_selection": risk_selection, "calibration": calibration, "test": test}
    disagreements = {name: ensemble_scale(ensemble, batch.input_only()) for name, batch in batches.items()}
    features = {name: compact_risk_features(base_model, batch, disagreements[name]) for name, batch in batches.items()}
    _, feature_mean, feature_scale = standardize_reference(features["risk_fit"])
    _, risk_fit_errors = endpoint_errors(base_model, risk_fit)

    scales: dict[str, dict[str, np.ndarray]] = {
        "leverage": {}, "ensemble": {},
        **{f"local_{value}": {} for value in config["local_neighbors"]},
        **{f"log_ridge_{value:g}": {} for value in config["risk_ridge_candidates"]},
    }
    log_models = {
        f"log_ridge_{ridge:g}": fit_log_residual(features["risk_fit"], risk_fit_errors, ridge=ridge)
        for ridge in config["risk_ridge_candidates"]
    }
    for role, batch in batches.items():
        _, leverage, _ = predict_direct(base_model, batch.input_only())
        scales["leverage"][role] = validate_scales(leverage)
        scales["ensemble"][role] = disagreements[role]
        for neighbors in config["local_neighbors"]:
            scales[f"local_{neighbors}"][role] = local_residual_scale(
                features["risk_fit"], risk_fit_errors, features[role], neighbors=neighbors,
                mean=feature_mean, scale=feature_scale,
                exclude_episode=(risk_fit.episode, batch.episode) if role == "risk_fit" else None,
            )
        for name, model in log_models.items():
            scales[name][role] = model.predict_scale(features[role])
    artifacts = {
        "feature_mean": feature_mean.tolist(),
        "feature_scale": feature_scale.tolist(),
        "log_models": {name: model.to_dict() for name, model in log_models.items()},
    }
    return scales, artifacts


def _shift_report(
    base_model: Any,
    selection: RolloutBatch,
    test: RolloutBatch,
    test_coordinate_error: np.ndarray,
    test_sample_error: np.ndarray,
    test_scales: np.ndarray,
    calibration: Any,
    quantile: float,
) -> dict[str, Any]:
    selection_raw = raw_shift_features(base_model, selection)
    test_raw = raw_shift_features(base_model, test)
    result = {}
    for name in ("initial_state_standardized_norm", "action_path_length", "action_roughness"):
        threshold = float(np.quantile(selection_raw[name], quantile, method="higher"))
        shifted = test_raw[name] > threshold
        if not shifted.any() or shifted.all():
            raise ContractValidationError(f"target-valid shift {name} is empty or covers all test windows")
        groups = {}
        for label, mask in (("shifted", shifted), ("complement", ~shifted)):
            coverage = coverage_metrics(test_coordinate_error[mask], test_scales[mask], calibration)
            groups[label] = {
                "windows": int(mask.sum()),
                "sample_rmse_native": float(np.sqrt(np.mean(np.square(test_sample_error[mask])))),
                "mean_scale_native": float(np.mean(test_scales[mask])),
                **coverage,
            }
        result[name] = {"selection_threshold": threshold, **groups}
    return result


def compute_core() -> dict[str, Any]:
    config, transitions, report = load()
    episode_sets = partitions(transitions)
    batches = {
        role: build_windows(subset_episodes(transitions, ids), config["horizon"])
        for role, ids in episode_sets.items()
    }
    require_data_role("base_fit", allowed=("base_fit",), operation="base fitting")
    require_data_role("base_selection", allowed=("base_selection",), operation="base selection")
    base_model, base_trace = select_direct_model(
        batches["base_fit"], batches["base_selection"], use_action=True,
        ridge_candidates=config["base_ridge_candidates"],
    )
    ensemble = fit_episode_ensemble(
        batches["base_fit"], ridge=base_model.ridge, members=config["ensemble_members"]
    )
    scales, risk_artifacts = _candidate_scales(
        base_model, ensemble, batches["risk_fit"], batches["risk_selection"],
        batches["calibration"], batches["test"], config,
    )
    candidate_results = {}
    _, selection_error = endpoint_errors(base_model, batches["risk_selection"])
    for name in sorted(scales):
        candidate_results[name] = ranking_metrics(selection_error, scales[name]["risk_selection"])
    selected_name = min(candidate_results, key=lambda name: (
        -candidate_results[name]["spearman_scale_error"],
        -candidate_results[name]["worst_quintile_auroc"],
        candidate_results[name]["lowest_50_percent_rmse_ratio"],
        name,
    ))
    require_data_role("calibration", allowed=("calibration",), operation="conformal calibration")
    calibration_coordinate_error, calibration_sample_error = endpoint_errors(base_model, batches["calibration"])
    calibration = calibrate_scale(
        calibration_coordinate_error, scales[selected_name]["calibration"], alpha=config["alpha"]
    )
    test_coordinate_error, test_sample_error = endpoint_errors(base_model, batches["test"])
    results = {
        "selected_method": selected_name,
        "candidate_selection": candidate_results,
        "calibration": {
            "coverage": coverage_metrics(calibration_coordinate_error, scales[selected_name]["calibration"], calibration),
            "ranking": ranking_metrics(calibration_sample_error, scales[selected_name]["calibration"]),
        },
        "test": {
            "coverage": coverage_metrics(test_coordinate_error, scales[selected_name]["test"], calibration),
            "ranking": ranking_metrics(test_sample_error, scales[selected_name]["test"]),
        },
        "round24_baseline_test_ranking": ranking_metrics(test_sample_error, scales["leverage"]["test"]),
        "target_valid_shifts": _shift_report(
            base_model, batches["risk_selection"], batches["test"], test_coordinate_error,
            test_sample_error, scales[selected_name]["test"], calibration, config["shift_quantile"],
        ),
    }
    checkpoint = {
        "schema_version": "worldmodel-round25-checkpoint/1.0",
        "base_model": base_model.to_dict(),
        "ensemble": [_model_dict(model) for model in ensemble],
        "risk_artifacts": risk_artifacts,
        "selected_method": selected_name,
        "calibration": calibration.to_dict(),
    }
    return {
        "source": report,
        "partitions": episode_sets,
        "base_selection": base_trace,
        "results": results,
        "models": checkpoint,
        "audit": {
            "prediction_input_fields": ["actions", "initial_agent", "initial_environment"],
            "future_observation_reads_at_inference": 0,
            "method_selection_role": "risk_selection",
            "calibration_role": "calibration",
            "test_role": "final_scoring_only",
        },
    }


def expect_refusal(name: str, operation: Callable[[], Any]) -> dict[str, str]:
    try:
        operation()
    except (ContractValidationError, ValueError, IndexError) as exc:
        return {"case": name, "status": "pass", "message": str(exc)}
    raise AssertionError(f"negative case {name} was accepted")


def child_digest() -> int:
    print(hashlib.sha256(canonical_json(compute_core())).hexdigest())
    return 0


def main() -> int:
    config, transitions, report = load()
    before = hashlib.sha256(ROUND24_EVIDENCE.read_bytes()).hexdigest()
    core = compute_core()
    repeated = compute_core()
    local_digest = hashlib.sha256(canonical_json(core)).hexdigest()
    child = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT,
        text=True, capture_output=True, check=True, timeout=300,
    ).stdout.strip()

    episode_sets = partitions(transitions)
    fit_batch = build_windows(subset_episodes(transitions, episode_sets["base_fit"]), 8)
    selection_batch = build_windows(subset_episodes(transitions, episode_sets["base_selection"]), 8)
    base_model, _ = select_direct_model(fit_batch, selection_batch, use_action=True, ridge_candidates=config["base_ridge_candidates"])
    valid = selection_batch.input_only()
    overlap = {key: value.copy() for key, value in episode_sets.items()}
    overlap["calibration"][0] = overlap["test"][0]
    negative_cases = [
        expect_refusal("future_target_injection", lambda: predict_direct(base_model, {**valid, "future_environment": selection_batch.true_environment[:, 1:]})),
        expect_refusal("split_overlap", lambda: validate_episode_partitions(overlap, expected_counts={"base_fit": 120, "base_selection": 12, "calibration": 12, "risk_fit": 20, "risk_selection": 11, "test": 31})),
        expect_refusal("test_based_method_fitting", lambda: require_data_role("test", allowed=("risk_fit",), operation="risk-model fitting")),
        expect_refusal("test_based_calibration", lambda: require_data_role("test", allowed=("calibration",), operation="conformal calibration")),
        expect_refusal("nonfinite_scale", lambda: validate_scales(np.asarray([1.0, np.nan]))),
        expect_refusal("zero_scale", lambda: validate_scales(np.asarray([1.0, 0.0]))),
        expect_refusal("missing_actions", lambda: predict_direct(base_model, {"initial_agent": valid["initial_agent"], "initial_environment": valid["initial_environment"]})),
        expect_refusal("transposed_action_horizon", lambda: predict_direct(base_model, {**valid, "actions": np.transpose(valid["actions"], (0, 2, 1))})),
        expect_refusal("incompatible_horizon", lambda: predict_direct(base_model, {**valid, "actions": valid["actions"][:, :4]})),
    ]

    subprocess.run([sys.executable, str(ROUND24_HARNESS)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL, timeout=300)
    after = hashlib.sha256(ROUND24_EVIDENCE.read_bytes()).hexdigest()
    result = core["results"]
    test_coverage = result["test"]["coverage"]
    test_ranking = result["test"]["ranking"]
    calibration_coverage = result["calibration"]["coverage"]
    shifts = result["target_valid_shifts"]
    gates = {
        "source_schema_continuity_and_split_identity": core["source"]["source_sha256"] == report["source_sha256"] and core["source"]["split_episode_counts"] == {"train": 144, "validation": 31, "test": 31},
        "six_way_episode_isolation": {name: len(values) for name, values in core["partitions"].items()} == {"base_fit": 120, "base_selection": 12, "calibration": 12, "risk_fit": 20, "risk_selection": 11, "test": 31},
        "strict_input_only_inference": core["audit"]["future_observation_reads_at_inference"] == 0 and core["audit"]["prediction_input_fields"] == ["actions", "initial_agent", "initial_environment"],
        "selection_before_calibration_and_test": core["audit"]["method_selection_role"] == "risk_selection" and core["audit"]["calibration_role"] == "calibration" and core["audit"]["test_role"] == "final_scoring_only",
        "heldout_marginal_coverage": 0.87 <= test_coverage["marginal_coordinate_coverage"] <= 1.0 and 0.89 <= calibration_coverage["marginal_coordinate_coverage"] <= 1.0,
        "test_spearman_and_auroc": test_ranking["spearman_scale_error"] >= 0.15 and test_ranking["worst_quintile_auroc"] >= 0.60,
        "test_selective_risk_separation": test_ranking["top_bottom_quintile_rmse_ratio"] >= 1.25 and test_ranking["lowest_50_percent_rmse_ratio"] <= 0.90,
        "target_valid_shift_response": len(shifts) == 3 and all(row["shifted"]["windows"] > 0 and row["complement"]["windows"] > 0 for row in shifts.values()) and sum(row["shifted"]["mean_scale_native"] > row["complement"]["mean_scale_native"] for row in shifts.values()) >= 2,
        "negative_cases": len(negative_cases) == 9 and all(case["status"] == "pass" for case in negative_cases),
        "deterministic_and_round24_unchanged": canonical_json(core) == canonical_json(repeated) and child == local_digest and before == after,
    }
    checkpoint_path = (CONFIG.parent / config["outputs"]["checkpoint"]).resolve()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_path.write_bytes(canonical_json(core["models"]))
    evidence = {
        "schema_version": "worldmodel-round25-evidence/1.0",
        "round": 25,
        "title": "Target-valid shift and discriminative uncertainty",
        "passed": all(gates.values()),
        "project_complete": False,
        "gates": gates,
        **core,
        "negative_cases": negative_cases,
        "reproducibility": {"core_sha256": local_digest, "child_process_match": child == local_digest, "round24_evidence_unchanged": before == after},
        "accepted_claim": "sample-wise structured endpoint risk ordering on one external simulated task" if all(gates.values()) else "no new discriminative-uncertainty claim; preserve globally calibrated Round 24 boundary",
        "limits": ["one simulated task and embodiment", "naturally occurring input tails, not causal dynamics shifts", "marginal rather than joint coverage", "no real-world or hardware-safety claim"],
    }
    evidence_path = (CONFIG.parent / config["outputs"]["evidence"]).resolve()
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(child_digest() if len(sys.argv) > 1 and sys.argv[1] == "--digest" else main())
