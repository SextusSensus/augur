"""Round 08 Gauntlet: first learned one-step action-conditioned dynamics."""

from __future__ import annotations

import hashlib
import inspect
import json
import math
import random
import sys
import traceback
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from worldmodel.src import (  # noqa: E402
    ContractValidationError,
    FEATURE_NAMES,
    FORBIDDEN_INPUT_FIELDS,
    Quantity,
    ReplayDataset,
    ResidualDynamicsModel,
    analytical_baseline,
    evaluate_learned_model,
    evaluate_position_baseline,
    feature_vector,
    generate_benchmark,
    load_checkpoint,
    load_dataset,
    persistence_baseline,
    save_checkpoint,
    train_residual_dynamics,
)


CONFIG_PATH = ROOT / "configs" / "round08_residual.json"
EVIDENCE_PATH = ROOT / "data" / "round-08-learned-dynamics.json"
CHECKPOINT_PATH = ROOT / "checkpoints" / "round-08-residual-v0_1.json"
CONFIG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
REPLAY = load_dataset(ROOT / CONFIG["dataset_directory"])
TRAINING = train_residual_dynamics(REPLAY, ridge_candidates=CONFIG["ridge_candidates"])
MODEL = TRAINING.model
TEST_METRICS: dict[str, Any] | None = None


@dataclass(frozen=True)
class CaseResult:
    name: str
    passed: bool
    evidence: dict[str, Any]
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "evidence": self.evidence, "error": self.error}


def _true_position(step: Any) -> tuple[float, float]:
    entity_id = "object" if step.action.verb == "push_velocity" else "robot"
    entity = next(item for item in step.next_state.entities if item.entity_id == entity_id)
    value = entity.properties["position"].si_value()
    return (value[0], value[1])


def check_train_validation_selection_isolated() -> dict[str, Any]:
    train_ids = set(TRAINING.train_episode_ids)
    validation_ids = set(TRAINING.validation_episode_ids)
    test_ids = set(REPLAY.manifest.split_episode_ids["test"])
    assert not train_ids & validation_ids
    assert not train_ids & test_ids
    assert not validation_ids & test_ids
    assert TRAINING.test_episode_ids_used == ()
    source = inspect.getsource(train_residual_dynamics)
    assert 'steps("test")' not in source and "steps('test')" not in source
    selected = min(TRAINING.selection_trace, key=lambda row: (row["validation_rmse_m"], row["ridge_lambda"]))
    assert selected["ridge_lambda"] == MODEL.ridge_lambda
    return {
        "train_episode_count": len(train_ids),
        "validation_episode_count": len(validation_ids),
        "held_out_test_episode_count": len(test_ids),
        "selection_trace": TRAINING.selection_trace,
        "selected_ridge_lambda": MODEL.ridge_lambda,
        "train_rmse_m": TRAINING.train_rmse_m,
        "validation_rmse_m": TRAINING.selected_validation_rmse_m,
    }


def check_one_time_test_and_baseline_comparison() -> dict[str, Any]:
    global TEST_METRICS
    assert TEST_METRICS is None, "frozen test evaluation must occur once per harness process"
    learned = evaluate_learned_model(MODEL, REPLAY.steps("test"))
    persistence = evaluate_position_baseline(REPLAY, "test", persistence_baseline)
    analytical = evaluate_position_baseline(REPLAY, "test", analytical_baseline)
    ratios = {
        "learned_to_persistence": learned["rmse_m"] / persistence["rmse_m"],
        "learned_to_analytical": learned["rmse_m"] / analytical["rmse_m"],
    }
    thresholds = CONFIG["pass_thresholds"]
    assert ratios["learned_to_persistence"] <= thresholds["learned_to_persistence_rmse_ratio_max"]
    assert ratios["learned_to_analytical"] <= thresholds["learned_to_analytical_rmse_ratio_max"]
    assert learned["task_rmse_m"]["push"] < analytical["task_rmse_m"]["push"]
    assert learned["task_rmse_m"]["reach"] < 0.001
    TEST_METRICS = {"learned": learned, "persistence": persistence, "analytical": analytical, "ratios": ratios}
    return TEST_METRICS


def check_action_conditioning_and_shuffle_counterexample() -> dict[str, Any]:
    assert TEST_METRICS is not None, "test metrics must be established first"
    test_steps = list(REPLAY.steps("test"))
    shuffled_errors: list[float] = []
    for verb in ("cartesian_velocity", "push_velocity"):
        task_steps = [step for step in test_steps if step.action.verb == verb]
        actions = [step.action for step in task_steps]
        random.Random(99).shuffle(actions)
        for step, action in zip(task_steps, actions, strict=True):
            shuffled_errors.append(math.dist(MODEL.predict_position(step, action=action), _true_position(step)))
    shuffled_rmse = math.sqrt(sum(error * error for error in shuffled_errors) / len(shuffled_errors))
    degradation = shuffled_rmse / TEST_METRICS["learned"]["rmse_m"]
    assert degradation >= CONFIG["pass_thresholds"]["shuffled_action_degradation_min"]

    step = next(item for item in test_steps if item.action.verb == "push_velocity")
    velocity = step.action.parameters["velocity"]
    assert isinstance(velocity, Quantity)
    reversed_velocity = replace(velocity, value=tuple(-value for value in velocity.value))
    reversed_action = replace(step.action, parameters={**step.action.parameters, "velocity": reversed_velocity})
    original_prediction = MODEL.predict_position(step)
    reversed_prediction = MODEL.predict_position(step, action=reversed_action)
    assert math.dist(original_prediction, reversed_prediction) > 0.01
    return {
        "correct_action_rmse_m": TEST_METRICS["learned"]["rmse_m"],
        "shuffled_action_rmse_m": shuffled_rmse,
        "shuffled_degradation_factor": degradation,
        "counterfactual_original_prediction_m": original_prediction,
        "counterfactual_reversed_prediction_m": reversed_prediction,
    }


def check_hidden_generator_parameter_is_not_input() -> dict[str, Any]:
    assert not set(FEATURE_NAMES) & set(FORBIDDEN_INPUT_FIELDS)
    assert tuple(CONFIG["forbidden_features"]) == FORBIDDEN_INPUT_FIELDS
    source = inspect.getsource(feature_vector)
    assert "execution_metadata" not in source
    step = REPLAY.steps("train")[0]
    changed_metadata = {**step.execution_metadata, "contact_efficiency": 99_999.0}
    tampered = replace(step, execution_metadata=changed_metadata)
    assert np.array_equal(feature_vector(step), feature_vector(tampered))
    return {
        "feature_count": len(FEATURE_NAMES),
        "feature_names": FEATURE_NAMES,
        "forbidden_fields": FORBIDDEN_INPUT_FIELDS,
        "tampered_hidden_parameter_changes_features": False,
    }


def check_checkpoint_roundtrip_and_lineage() -> dict[str, Any]:
    training_metadata = {
        "experiment_id": CONFIG["experiment_id"],
        "config_path": "configs/round08_residual.json",
        "dataset_id": REPLAY.manifest.dataset_id,
        "train_episode_ids": list(TRAINING.train_episode_ids),
        "validation_episode_ids": list(TRAINING.validation_episode_ids),
        "selection_metric": CONFIG["selection_metric"],
        "numpy_version": np.__version__,
    }
    save_checkpoint(CHECKPOINT_PATH, MODEL, training=training_metadata)
    restored = load_checkpoint(CHECKPOINT_PATH, expected_dataset_sha256=REPLAY.manifest.record_sha256)
    sample = REPLAY.steps("validation")[:10]
    assert all(restored.predict_position(step) == MODEL.predict_position(step) for step in sample)
    checkpoint_bytes = CHECKPOINT_PATH.read_bytes()
    try:
        load_checkpoint(CHECKPOINT_PATH, expected_dataset_sha256="0" * 64)
    except ContractValidationError as error:
        lineage_rejection = str(error)
    else:
        raise AssertionError("checkpoint was accepted against the wrong dataset")
    return {
        "checkpoint": str(CHECKPOINT_PATH.relative_to(ROOT)).replace("\\", "/"),
        "checkpoint_sha256": hashlib.sha256(checkpoint_bytes).hexdigest(),
        "checkpoint_bytes": len(checkpoint_bytes),
        "parameter_count": MODEL.parameter_count,
        "roundtrip_predictions_identical": True,
        "lineage_rejection": lineage_rejection,
    }


def check_training_reproducibility_and_numerical_health() -> dict[str, Any]:
    repeated = train_residual_dynamics(REPLAY, ridge_candidates=CONFIG["ridge_candidates"])
    assert repeated.model.ridge_lambda == MODEL.ridge_lambda
    assert np.array_equal(repeated.model.weights, MODEL.weights)
    assert np.array_equal(repeated.model.intercept, MODEL.intercept)
    assert np.isfinite(MODEL.weights).all() and np.isfinite(MODEL.intercept).all()
    assert MODEL.parameter_count == 34
    return {
        "weights_bitwise_reproducible": True,
        "all_parameters_finite": True,
        "parameter_count": MODEL.parameter_count,
        "training_wall_time_s": TRAINING.wall_time_s,
        "repeated_training_wall_time_s": repeated.wall_time_s,
    }


def check_new_seed_same_distribution_diagnostic() -> dict[str, Any]:
    trajectories, manifest = generate_benchmark(seed=999)
    diagnostic = ReplayDataset(trajectories, manifest)
    learned = evaluate_learned_model(MODEL, diagnostic.steps("test"))
    persistence = evaluate_position_baseline(diagnostic, "test", persistence_baseline)
    analytical = evaluate_position_baseline(diagnostic, "test", analytical_baseline)
    ratio = learned["rmse_m"] / analytical["rmse_m"]
    assert learned["rmse_m"] < persistence["rmse_m"]
    assert ratio <= CONFIG["pass_thresholds"]["new_seed_to_analytical_rmse_ratio_max"]
    return {
        "classification": "same-distribution-new-seed-diagnostic-not-frozen-test",
        "seed": 999,
        "learned": learned,
        "persistence": persistence,
        "analytical": analytical,
        "learned_to_analytical_ratio": ratio,
    }


def check_malformed_training_and_checkpoint_fail_closed() -> dict[str, Any]:
    rejected: dict[str, str] = {}
    for name, candidates in (("empty_candidates", ()), ("negative_regularization", (-1.0,)), ("nonfinite_regularization", (float("nan"),))):
        try:
            train_residual_dynamics(REPLAY, ridge_candidates=candidates)
        except ContractValidationError as error:
            rejected[name] = str(error)
        else:
            raise AssertionError(f"{name} was accepted")
    checkpoint = json.loads(CHECKPOINT_PATH.read_text(encoding="utf-8"))
    checkpoint["feature_names"] = checkpoint["feature_names"][:-1]
    try:
        ResidualDynamicsModel.from_checkpoint(checkpoint)
    except ContractValidationError as error:
        rejected["feature_schema_mismatch"] = str(error)
    else:
        raise AssertionError("mismatched feature schema was accepted")
    checkpoint = json.loads(CHECKPOINT_PATH.read_text(encoding="utf-8"))
    checkpoint["weights"][0][0] = float("nan")
    try:
        ResidualDynamicsModel.from_checkpoint(checkpoint)
    except ContractValidationError as error:
        rejected["nonfinite_checkpoint"] = str(error)
    else:
        raise AssertionError("non-finite checkpoint was accepted")
    return {"rejected": rejected}


def run_case(name: str, function: Callable[[], dict[str, Any]]) -> CaseResult:
    try:
        return CaseResult(name=name, passed=True, evidence=function())
    except Exception as error:
        return CaseResult(name=name, passed=False, evidence={}, error="".join(traceback.format_exception_only(type(error), error)).strip())


def main() -> int:
    checks = (
        ("train_validation_selection_excludes_test", check_train_validation_selection_isolated),
        ("one_time_frozen_test_beats_baselines", check_one_time_test_and_baseline_comparison),
        ("actions_causally_change_predictions", check_action_conditioning_and_shuffle_counterexample),
        ("hidden_generator_parameter_is_forbidden", check_hidden_generator_parameter_is_not_input),
        ("checkpoint_roundtrip_and_dataset_lineage", check_checkpoint_roundtrip_and_lineage),
        ("training_is_reproducible_and_finite", check_training_reproducibility_and_numerical_health),
        ("new_seed_same_distribution_diagnostic", check_new_seed_same_distribution_diagnostic),
        ("malformed_inputs_fail_closed", check_malformed_training_and_checkpoint_fail_closed),
    )
    results = [run_case(name, function) for name, function in checks]
    report = {
        "schema_version": "1.0",
        "round": "08",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "hypothesis": "A compact learned residual can correct misspecified one-step contact dynamics using canonical state and action features.",
        "checks": [result.to_dict() for result in results],
        "summary": {"passed": sum(result.passed for result in results), "total": len(results)},
        "claim_boundary": "Learned one-step structured-state dynamics in one synthetic planar benchmark; no calibrated uncertainty, long-horizon, cross-embodiment, or real-world claim.",
    }
    EVIDENCE_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for result in results:
        print(f"{'PASS' if result.passed else 'FAIL'} {result.name}{'' if result.error is None else ': ' + result.error}")
    print(f"ROUND_08: {report['summary']['passed']}/{report['summary']['total']} PASS")
    print(f"EVIDENCE: {EVIDENCE_PATH}")
    print(f"CHECKPOINT: {CHECKPOINT_PATH}")
    return 0 if all(result.passed for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
