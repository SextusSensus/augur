"""Round 24 Gauntlet: direct multi-horizon prediction and calibrated uncertainty."""

from __future__ import annotations

import dataclasses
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
    calibrate_conformal, endpoint_metrics, model_payload, predict_direct,
    select_direct_model, uncertainty_metrics, validate_episode_partitions,
)
from src.sequence_dynamics import build_windows, persistence_rollout, rollout, rollout_metrics, select_models
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round24_multi_horizon_uncertainty.json"
ROUND19_CONFIG = ROOT / "configs" / "round19_independent_structured_data.json"
ROUND23_EVIDENCE = ROOT / "data" / "round-23-external-long-horizon.json"
ROUND23_HARNESS = ROOT / "experiments" / "23_external_long_horizon_harness.py"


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


def frozen_partitions(transitions: VectorTransitions, config: dict[str, Any]) -> dict[str, list[int]]:
    original = {
        name: sorted(int(value) for value in np.unique(transitions.episode[transitions.split == name]))
        for name in ("train", "validation", "test")
    }
    train = original["train"]
    partitions = {
        "fit": train[:config["fit_episode_count"]],
        "selection": train[config["fit_episode_count"]:config["fit_episode_count"] + config["selection_episode_count"]],
        "calibration": train[-config["calibration_episode_count"]:],
        "validation": original["validation"],
        "test": original["test"],
    }
    return validate_episode_partitions(partitions, expected_counts={
        "fit": 120, "selection": 12, "calibration": 12, "validation": 31, "test": 31,
    })


def compute_core() -> dict[str, Any]:
    config, transitions, report = load()
    partitions = frozen_partitions(transitions, config)
    fit_transitions = subset_episodes(transitions, partitions["fit"])
    selection_transitions = subset_episodes(transitions, partitions["selection"])
    calibration_transitions = subset_episodes(transitions, partitions["calibration"])
    test_transitions = subset_episodes(transitions, partitions["test"])

    # Frozen Round 23 comparator is reconstructed from its declared train and validation data.
    round23_train = transitions.subset("train")
    round23_validation = transitions.subset("validation")
    round23_environment, round23_agent, _ = select_models(
        round23_train, round23_validation, use_action=True,
        ridge_candidates=config["ridge_candidates"], selection_horizon=4,
    )

    results: dict[str, Any] = {}
    packages: dict[str, Any] = {}
    selections: dict[str, Any] = {}
    audits: list[dict[str, Any]] = []
    for horizon in config["horizons"]:
        batches = {
            "fit": build_windows(fit_transitions, horizon),
            "selection": build_windows(selection_transitions, horizon),
            "calibration": build_windows(calibration_transitions, horizon),
            "test": build_windows(test_transitions, horizon),
        }
        conditioned, conditioned_trace = select_direct_model(
            batches["fit"], batches["selection"], use_action=True,
            ridge_candidates=config["ridge_candidates"],
        )
        ablated, ablated_trace = select_direct_model(
            batches["fit"], batches["selection"], use_action=False,
            ridge_candidates=config["ridge_candidates"],
        )
        calibration = calibrate_conformal(conditioned, batches["calibration"], alpha=config["alpha"])
        direct_prediction, leverage, audit = predict_direct(conditioned, batches["test"].input_only())
        ablated_prediction, _, _ = predict_direct(ablated, batches["test"].input_only())
        persistence_prediction = batches["test"].true_environment[:, 0]
        autoregressive_agent, autoregressive_environment, autoregressive_audit = rollout(
            batches["test"].input_only(), horizon, round23_environment, round23_agent,
        )
        stress_input = batches["test"].input_only()
        stress_input["actions"] = (
            stress_input["initial_agent"][:, None, :]
            + config["stress_action_scale"]
            * (stress_input["actions"] - stress_input["initial_agent"][:, None, :])
        )
        _, stress_leverage, stress_audit = predict_direct(conditioned, stress_input)
        audits.append({"horizon": horizon, "direct": audit, "autoregressive": autoregressive_audit, "stress": stress_audit})
        results[str(horizon)] = {
            "direct_action_conditioned": endpoint_metrics(batches["test"], direct_prediction),
            "direct_action_ablated": endpoint_metrics(batches["test"], ablated_prediction),
            "persistence": endpoint_metrics(batches["test"], persistence_prediction),
            "round23_autoregressive": {
                key: value for key, value in rollout_metrics(
                    batches["test"], autoregressive_agent, autoregressive_environment
                ).items() if key != "environment_all_steps_rmse_native"
            },
            "calibration_uncertainty": uncertainty_metrics(conditioned, calibration, batches["calibration"]),
            "test_uncertainty": uncertainty_metrics(conditioned, calibration, batches["test"]),
            "stress_diagnostic": {
                "action_scale_about_initial_agent": config["stress_action_scale"],
                "mean_leverage": float(np.mean(stress_leverage)),
                "nominal_test_mean_leverage": float(np.mean(leverage)),
                "mean_leverage_ratio": float(np.mean(stress_leverage) / np.mean(leverage)),
                "target_valid_performance_claim": False,
            },
        }
        packages[str(horizon)] = {
            "conditioned": model_payload(conditioned, calibration),
            "action_ablated_model": ablated.to_dict(),
        }
        selections[str(horizon)] = {
            "conditioned": conditioned_trace,
            "action_ablated": ablated_trace,
        }
    return {
        "source": report,
        "partitions": partitions,
        "results": results,
        "models": {"schema_version": "worldmodel-round24-checkpoint/1.0", "horizons": packages},
        "selection": selections,
        "audits": audits,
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
    before = hashlib.sha256(ROUND23_EVIDENCE.read_bytes()).hexdigest()
    core = compute_core()
    repeated = compute_core()
    local_digest = hashlib.sha256(canonical_json(core)).hexdigest()
    child = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT,
        text=True, capture_output=True, check=True, timeout=240,
    ).stdout.strip()

    partitions = frozen_partitions(transitions, config)
    calibration_batch = build_windows(subset_episodes(transitions, partitions["calibration"]), 4)
    fit_batch = build_windows(subset_episodes(transitions, partitions["fit"]), 4)
    selection_batch = build_windows(subset_episodes(transitions, partitions["selection"]), 4)
    model, _ = select_direct_model(fit_batch, selection_batch, use_action=True, ridge_candidates=config["ridge_candidates"])
    valid = calibration_batch.input_only()
    overlap = {key: value.copy() for key, value in partitions.items()}
    overlap["calibration"][0] = overlap["test"][0]
    negative_cases = [
        expect_refusal("missing_actions", lambda: predict_direct(model, {"initial_agent": valid["initial_agent"], "initial_environment": valid["initial_environment"]})),
        expect_refusal("reordered_action_horizon", lambda: predict_direct(model, {**valid, "actions": np.transpose(valid["actions"], (0, 2, 1))})),
        expect_refusal("nonfinite_input", lambda: predict_direct(model, {**valid, "actions": np.full(valid["actions"].shape, np.nan)})),
        expect_refusal("future_state_injection", lambda: predict_direct(model, {**valid, "future_environment": calibration_batch.true_environment[:, 1:]})),
        expect_refusal("split_overlap", lambda: validate_episode_partitions(overlap, expected_counts={"fit": 120, "selection": 12, "calibration": 12, "validation": 31, "test": 31})),
        expect_refusal("calibration_from_test", lambda: validate_episode_partitions({**partitions, "calibration": partitions["test"][:12]}, expected_counts={"fit": 120, "selection": 12, "calibration": 12, "validation": 31, "test": 31})),
        expect_refusal("incompatible_model_horizon", lambda: calibrate_conformal(dataclasses.replace(model, horizon=8), calibration_batch, alpha=config["alpha"])),
    ]

    subprocess.run([sys.executable, str(ROUND23_HARNESS)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL, timeout=240)
    after = hashlib.sha256(ROUND23_EVIDENCE.read_bytes()).hexdigest()
    results = core["results"]
    comparison_gates = {}
    coverage_gates = {}
    for horizon in config["horizons"]:
        row = results[str(horizon)]
        direct = row["direct_action_conditioned"]
        comparison_gates[str(horizon)] = {
            "beats_ablated_and_persistence_all": direct["environment_endpoint_rmse_native"] < min(row["direct_action_ablated"]["environment_endpoint_rmse_native"], row["persistence"]["environment_endpoint_rmse_native"]),
            "beats_ablated_and_persistence_dynamic": direct["dynamic_environment_endpoint_rmse_native"] < min(row["direct_action_ablated"]["dynamic_environment_endpoint_rmse_native"], row["persistence"]["dynamic_environment_endpoint_rmse_native"]),
        }
        coverage_gates[str(horizon)] = {
            label: config["minimum_test_coverage"] <= row[label]["marginal_coordinate_coverage"] <= 1.0
            for label in ("calibration_uncertainty", "test_uncertainty")
        }
    h8 = results["8"]
    gates = {
        "source_and_original_split_identity": core["source"]["source_sha256"] == report["source_sha256"] and core["source"]["split_episode_counts"] == {"train": 144, "validation": 31, "test": 31},
        "five_way_episode_isolation": {key: len(value) for key, value in core["partitions"].items()} == {"fit": 120, "selection": 12, "calibration": 12, "validation": 31, "test": 31},
        "strict_no_future_observation_api": all(item["direct"]["future_observation_reads"] == item["stress"]["future_observation_reads"] == 0 for item in core["audits"]),
        "direct_beats_ablated_and_persistence": all(all(value.values()) for value in comparison_gates.values()),
        "horizon8_beats_round23_autoregressive": h8["direct_action_conditioned"]["environment_endpoint_rmse_native"] < h8["round23_autoregressive"]["environment_endpoint_rmse_native"] and h8["direct_action_conditioned"]["dynamic_environment_endpoint_rmse_native"] < h8["round23_autoregressive"]["dynamic_environment_endpoint_rmse_native"],
        "marginal_coverage": all(all(value.values()) for value in coverage_gates.values()),
        "finite_nonnegative_horizon_aware_uncertainty": all(all(np.isfinite(row["test_uncertainty"][key]) and row["test_uncertainty"][key] >= 0 for key in ("mean_half_width_native", "minimum_half_width_native", "maximum_half_width_native")) for row in results.values()) and results["8"]["test_uncertainty"]["mean_half_width_native"] >= results["4"]["test_uncertainty"]["mean_half_width_native"],
        "uncertainty_error_association_reported": all(np.isfinite(row["test_uncertainty"]["spearman_width_error"]) for row in results.values()),
        "negative_cases": len(negative_cases) == 7 and all(case["status"] == "pass" for case in negative_cases),
        "deterministic_and_round23_unchanged": canonical_json(core) == canonical_json(repeated) and child == local_digest and before == after,
    }
    checkpoint_path = (CONFIG.parent / config["outputs"]["checkpoint"]).resolve()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_path.write_bytes(canonical_json(core["models"]))
    evidence = {
        "schema_version": "worldmodel-round24-evidence/1.0",
        "round": 24,
        "title": "Multi-horizon robustness and uncertainty",
        "passed": all(gates.values()),
        "project_complete": False,
        "gates": gates,
        "comparison_gate_details": comparison_gates,
        "coverage_gate_details": coverage_gates,
        **core,
        "negative_cases": negative_cases,
        "reproducibility": {"core_sha256": local_digest, "child_process_match": child == local_digest, "round23_evidence_unchanged": before == after},
        "accepted_claim": "bounded direct multi-horizon structured endpoint prediction with held-out marginal uncertainty calibration on one external simulated task",
        "limits": ["single simulated task and embodiment", "source-native non-SI coordinates", "endpoint rather than full-trajectory prediction", "marginal rather than joint coverage", "no causal, real-world, autonomous-planning, or hardware-safety claim"],
    }
    evidence_path = (CONFIG.parent / config["outputs"]["evidence"]).resolve()
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(child_digest() if len(sys.argv) > 1 and sys.argv[1] == "--digest" else main())
