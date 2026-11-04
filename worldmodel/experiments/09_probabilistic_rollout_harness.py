"""Round 09 Gauntlet: multi-step prediction, calibration, belief, and shift."""

from __future__ import annotations

import hashlib
import inspect
import json
import math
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
    BeliefDisposition,
    CalibratedDynamicsEnsemble,
    ContractValidationError,
    DecisionStatus,
    Quantity,
    ReplayDataset,
    StructuredBeliefFilter,
    Uncertainty,
    UncertaintyKind,
    evaluate_rollout_baseline,
    evaluate_rollouts,
    load_dataset,
    load_ensemble_checkpoint,
    save_ensemble_checkpoint,
    train_calibrated_ensemble,
)
from worldmodel.src.probabilistic import DistributionShiftDetector  # noqa: E402


CONFIG_PATH = ROOT / "configs" / "round09_probabilistic.json"
EVIDENCE_PATH = ROOT / "data" / "round-09-probabilistic-rollout.json"
CHECKPOINT_PATH = ROOT / "checkpoints" / "round-09-ensemble-v0_1.json"
CONFIG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
REPLAY = load_dataset(ROOT / CONFIG["dataset_directory"])
ENSEMBLE = train_calibrated_ensemble(
    REPLAY,
    ridge_lambda=CONFIG["ridge_lambda"],
    member_count=CONFIG["ensemble_members"],
    seed=CONFIG["bootstrap_seed"],
    target_coverage=CONFIG["calibration_target"],
)
TEST_ROLLOUT: dict[str, Any] | None = None


@dataclass(frozen=True)
class CaseResult:
    name: str
    passed: bool
    evidence: dict[str, Any]
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "evidence": self.evidence, "error": self.error}


def check_bootstrap_and_calibration_exclude_test() -> dict[str, Any]:
    source = inspect.getsource(train_calibrated_ensemble)
    assert 'steps("test")' not in source and 'trajectories("test")' not in source
    assert ENSEMBLE.dataset_sha256 == REPLAY.manifest.record_sha256
    assert len(ENSEMBLE.members) == CONFIG["ensemble_members"]
    assert all(member.dataset_sha256 == REPLAY.manifest.record_sha256 for member in ENSEMBLE.members)
    assert ENSEMBLE.conformal_multiplier >= 1.0
    validation = evaluate_rollouts(ENSEMBLE, REPLAY.trajectories("validation"))
    assert validation["overall_coverage"] >= CONFIG["calibration_target"] - 0.02
    return {
        "training_episode_count": len(REPLAY.manifest.split_episode_ids["train"]),
        "calibration_episode_count": len(REPLAY.manifest.split_episode_ids["validation"]),
        "held_out_test_episode_count": len(REPLAY.manifest.split_episode_ids["test"]),
        "ensemble_members": len(ENSEMBLE.members),
        "learned_parameter_count": ENSEMBLE.parameter_count,
        "process_scale_by_task_m": ENSEMBLE.process_scale_by_task_m,
        "conformal_multiplier": ENSEMBLE.conformal_multiplier,
        "calibration_target": ENSEMBLE.target_coverage,
        "validation_rollout": validation,
    }


def check_frozen_test_multistep_and_baselines() -> dict[str, Any]:
    global TEST_ROLLOUT
    assert TEST_ROLLOUT is None
    learned = evaluate_rollouts(ENSEMBLE, REPLAY.trajectories("test"))
    persistence = evaluate_rollout_baseline(REPLAY.trajectories("test"), mode="persistence")
    analytical = evaluate_rollout_baseline(REPLAY.trajectories("test"), mode="analytical")
    ratio = learned["overall_rmse_m"] / analytical["overall_rmse_m"]
    assert learned["overall_rmse_m"] < analytical["overall_rmse_m"] < persistence["overall_rmse_m"]
    assert ratio <= CONFIG["pass_thresholds"]["maximum_model_to_analytical_rollout_rmse_ratio"]
    horizon_limit = CONFIG["useful_horizon_rmse_limit_m"]
    useful = max(
        int(horizon)
        for horizon, metrics in learned["by_horizon"].items()
        if metrics["rmse_m"] <= horizon_limit
    )
    assert useful >= CONFIG["pass_thresholds"]["minimum_useful_horizon"]
    assert learned["by_horizon"]["12"]["rmse_m"] > learned["by_horizon"]["1"]["rmse_m"]
    TEST_ROLLOUT = {
        "learned": learned,
        "persistence": persistence,
        "analytical": analytical,
        "learned_to_analytical_ratio": ratio,
        "useful_horizon_at_rmse_limit": useful,
        "rmse_limit_m": horizon_limit,
    }
    return TEST_ROLLOUT


def check_calibration_and_uncertainty_growth() -> dict[str, Any]:
    assert TEST_ROLLOUT is not None
    learned = TEST_ROLLOUT["learned"]
    operational_target = CONFIG["operational_coverage_target"]
    coverage_error = abs(learned["overall_coverage"] - operational_target)
    assert learned["overall_coverage"] >= CONFIG["pass_thresholds"]["minimum_test_coverage"]
    assert coverage_error <= CONFIG["pass_thresholds"]["maximum_test_coverage_error"]
    first = learned["by_horizon"]["1"]
    last = learned["by_horizon"]["12"]
    assert last["mean_interval_radius_m"] > first["mean_interval_radius_m"]
    assert last["mean_epistemic_std_m"] > first["mean_epistemic_std_m"]
    assert learned["mean_interval_radius_m"] < 0.25  # non-vacuous relative to 2 m workspace width
    return {
        "calibration_method": "episode-bootstrap spread plus task process floor and validation conformal scaling",
        "calibration_target": CONFIG["calibration_target"],
        "operational_target": operational_target,
        "test_empirical_coverage": learned["overall_coverage"],
        "absolute_coverage_error": coverage_error,
        "mean_interval_radius_m": learned["mean_interval_radius_m"],
        "horizon_1": first,
        "horizon_12": last,
        "note": "Four test episodes make per-horizon coverage estimates coarse; long-horizon undercoverage remains visible.",
    }


def _scaled_action_step(step: Any, scale: float) -> Any:
    velocity = step.action.parameters["velocity"]
    assert isinstance(velocity, Quantity)
    scaled = replace(velocity, value=tuple(value * scale for value in velocity.value))
    action = replace(step.action, parameters={**step.action.parameters, "velocity": scaled})
    return replace(step, action=action)


def _auroc(in_scores: list[float], out_scores: list[float]) -> float:
    wins = sum(out > inside for out in out_scores for inside in in_scores)
    ties = sum(out == inside for out in out_scores for inside in in_scores)
    return (wins + 0.5 * ties) / (len(in_scores) * len(out_scores))


def check_action_distribution_shift_changes_uncertainty() -> dict[str, Any]:
    in_steps = list(REPLAY.steps("test"))
    out_steps = [_scaled_action_step(step, CONFIG["ood_action_scale"]) for step in in_steps]
    in_predictions = [ENSEMBLE.predict(step) for step in in_steps]
    out_predictions = [ENSEMBLE.predict(step) for step in out_steps]
    in_scores = [prediction.ood_score for prediction in in_predictions]
    out_scores = [prediction.ood_score for prediction in out_predictions]
    false_positive_rate = sum(score > ENSEMBLE.detector.threshold for score in in_scores) / len(in_scores)
    true_positive_rate = sum(score > ENSEMBLE.detector.threshold for score in out_scores) / len(out_scores)
    auroc = _auroc(in_scores, out_scores)
    in_radius = sum(prediction.interval_radius_m for prediction in in_predictions) / len(in_predictions)
    out_radius = sum(prediction.interval_radius_m for prediction in out_predictions) / len(out_predictions)
    inflation = out_radius / in_radius
    thresholds = CONFIG["pass_thresholds"]
    assert false_positive_rate <= thresholds["maximum_id_false_positive_rate"]
    assert true_positive_rate >= thresholds["minimum_ood_true_positive_rate"]
    assert auroc >= thresholds["minimum_ood_auroc"]
    assert inflation >= thresholds["minimum_ood_radius_inflation"]
    assert any(prediction.shifted for prediction in out_predictions)
    return {
        "shift": f"action velocity multiplied by {CONFIG['ood_action_scale']}",
        "detector_threshold": ENSEMBLE.detector.threshold,
        "id_mean_score": sum(in_scores) / len(in_scores),
        "ood_mean_score": sum(out_scores) / len(out_scores),
        "id_false_positive_rate": false_positive_rate,
        "ood_true_positive_rate": true_positive_rate,
        "auroc": auroc,
        "id_mean_interval_radius_m": in_radius,
        "ood_mean_interval_radius_m": out_radius,
        "radius_inflation": inflation,
        "decision": "shifted inputs require hold/review rather than automatic execution",
    }


def _missing_observation_step(step: Any) -> Any:
    controlled_id = "object" if step.action.verb == "push_velocity" else "robot"
    entities = []
    for entity in step.observation.entities:
        if entity.entity_id == controlled_id:
            entities.append(replace(entity, properties={key: value for key, value in entity.properties.items() if key != "position"}))
        else:
            entities.append(entity)
    target = f"entities.{controlled_id}.position"
    uncertainty = Uncertainty(
        kind=UncertaintyKind.MISSING,
        target=target,
        confidence=0.5,
        description="Round 09 adversarial missing position.",
        source="round-09-harness",
    )
    observation = replace(
        step.observation,
        entities=tuple(entities),
        confidence=0.5,
        missing_fields=(target,),
        uncertainties=(uncertainty,),
    )
    return replace(step, observation=observation, observation_mask={**step.observation_mask, f"{controlled_id}_position": False})


def _conflicting_observation_step(step: Any, displacement_m: float = 0.2) -> Any:
    controlled_id = "object" if step.action.verb == "push_velocity" else "robot"
    entities = []
    for entity in step.observation.entities:
        if entity.entity_id != controlled_id:
            entities.append(entity)
            continue
        quantity = entity.properties["position"]
        assert isinstance(quantity, Quantity)
        value = quantity.value
        entities.append(replace(entity, properties={**entity.properties, "position": replace(quantity, value=(value[0] + displacement_m, value[1]))}))
    observation = replace(step.observation, entities=tuple(entities), confidence=0.8)
    return replace(step, observation=observation)


def check_belief_updates_change_execution_disposition() -> dict[str, Any]:
    belief_filter = StructuredBeliefFilter(ENSEMBLE)
    exact_step = next(step for step in REPLAY.steps("train") if not step.quality_flags)
    noisy_step = next(step for step in REPLAY.steps("train") if "noisy_observation" in step.quality_flags and not step.observation.missing_fields)
    naturally_missing = next(step for step in REPLAY.steps("train") if step.observation.missing_fields)
    exact = belief_filter.update(exact_step)
    noisy = belief_filter.update(noisy_step)
    missing_without_history = belief_filter.update(naturally_missing)

    trajectory = next(
        item for item in REPLAY.trajectories("train")
        if len(item.steps) >= 2 and all(not step.observation.missing_fields and "noisy_observation" not in step.quality_flags for step in item.steps[:2])
    )
    prior = belief_filter.update(trajectory.steps[0])
    missing_with_history = belief_filter.update(
        _missing_observation_step(trajectory.steps[1]),
        previous=prior,
        previous_step=trajectory.steps[0],
    )
    conflict = belief_filter.update(
        _conflicting_observation_step(trajectory.steps[1]),
        previous=prior,
        previous_step=trajectory.steps[0],
    )
    assert exact.status is DecisionStatus.ALLOWED and exact.disposition is BeliefDisposition.EXECUTE
    assert noisy.status is DecisionStatus.UNCERTAIN and noisy.disposition is BeliefDisposition.EXECUTE_CAUTIOUSLY
    assert missing_without_history.status is DecisionStatus.BLOCKED and missing_without_history.disposition is BeliefDisposition.REQUEST_OBSERVATION
    assert missing_with_history.used_history and missing_with_history.disposition is BeliefDisposition.HOLD_AND_REOBSERVE
    assert conflict.used_history and conflict.disposition is BeliefDisposition.STOP_AND_RECONCILE
    assert exact.position_std_m < noisy.position_std_m < conflict.position_std_m
    assert exact.may_execute and noisy.may_execute and not missing_without_history.may_execute and not missing_with_history.may_execute and not conflict.may_execute
    return {
        "exact": _belief_summary(exact),
        "noisy": _belief_summary(noisy),
        "missing_without_history": _belief_summary(missing_without_history),
        "missing_with_history": _belief_summary(missing_with_history),
        "conflicting": _belief_summary(conflict),
    }


def _belief_summary(estimate: Any) -> dict[str, Any]:
    return {
        "status": estimate.status.value,
        "disposition": estimate.disposition.value,
        "position_std_m": estimate.position_std_m if math.isfinite(estimate.position_std_m) else "infinite",
        "confidence": estimate.confidence,
        "used_history": estimate.used_history,
        "may_execute": estimate.may_execute,
        "reasons": estimate.reasons,
    }


def check_checkpoint_roundtrip_and_reproducibility() -> dict[str, Any]:
    metadata = {
        "experiment_id": CONFIG["experiment_id"],
        "config_path": "configs/round09_probabilistic.json",
        "dataset_id": REPLAY.manifest.dataset_id,
        "bootstrap_seed": CONFIG["bootstrap_seed"],
        "training_split": list(REPLAY.manifest.split_episode_ids["train"]),
        "calibration_split": list(REPLAY.manifest.split_episode_ids["validation"]),
    }
    save_ensemble_checkpoint(CHECKPOINT_PATH, ENSEMBLE, training=metadata)
    restored = load_ensemble_checkpoint(CHECKPOINT_PATH, expected_dataset_sha256=REPLAY.manifest.record_sha256)
    samples = REPLAY.steps("validation")[:5]
    assert all(restored.predict(step) == ENSEMBLE.predict(step) for step in samples)
    repeated = train_calibrated_ensemble(
        REPLAY,
        ridge_lambda=CONFIG["ridge_lambda"],
        member_count=CONFIG["ensemble_members"],
        seed=CONFIG["bootstrap_seed"],
        target_coverage=CONFIG["calibration_target"],
    )
    assert repeated.conformal_multiplier == ENSEMBLE.conformal_multiplier
    assert all(np.array_equal(left.weights, right.weights) for left, right in zip(repeated.members, ENSEMBLE.members, strict=True))
    payload = CHECKPOINT_PATH.read_bytes()
    return {
        "checkpoint": str(CHECKPOINT_PATH.relative_to(ROOT)).replace("\\", "/"),
        "checkpoint_bytes": len(payload),
        "checkpoint_sha256": hashlib.sha256(payload).hexdigest(),
        "parameter_count": ENSEMBLE.parameter_count,
        "member_count": len(ENSEMBLE.members),
        "roundtrip_predictions_identical": True,
        "retraining_bitwise_identical": True,
    }


def check_malformed_probabilistic_artifacts_fail_closed() -> dict[str, Any]:
    rejected: dict[str, str] = {}
    try:
        train_calibrated_ensemble(REPLAY, ridge_lambda=CONFIG["ridge_lambda"], member_count=2)
    except ContractValidationError as error:
        rejected["undersized_ensemble"] = str(error)
    else:
        raise AssertionError("undersized ensemble was accepted")
    try:
        DistributionShiftDetector.fit(REPLAY.steps("train"), REPLAY.steps("validation"), quantile=0.4)
    except ContractValidationError as error:
        rejected["invalid_shift_quantile"] = str(error)
    else:
        raise AssertionError("invalid shift quantile was accepted")
    try:
        load_ensemble_checkpoint(CHECKPOINT_PATH, expected_dataset_sha256="0" * 64)
    except ContractValidationError as error:
        rejected["wrong_dataset_lineage"] = str(error)
    else:
        raise AssertionError("wrong ensemble lineage was accepted")
    payload = json.loads(CHECKPOINT_PATH.read_text(encoding="utf-8"))
    payload["conformal_multiplier"] = float("nan")
    malformed = CHECKPOINT_PATH.with_name(".round09-malformed-checkpoint.json")
    malformed.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    try:
        load_ensemble_checkpoint(malformed)
    except ContractValidationError as error:
        rejected["nonfinite_calibration"] = str(error)
    else:
        raise AssertionError("non-finite calibration was accepted")
    finally:
        malformed.unlink(missing_ok=True)
    return {"rejected": rejected}


def run_case(name: str, function: Callable[[], dict[str, Any]]) -> CaseResult:
    try:
        return CaseResult(name=name, passed=True, evidence=function())
    except Exception as error:
        return CaseResult(name=name, passed=False, evidence={}, error="".join(traceback.format_exception_only(type(error), error)).strip())


def main() -> int:
    checks = (
        ("bootstrap_and_calibration_exclude_test", check_bootstrap_and_calibration_exclude_test),
        ("frozen_test_multistep_beats_rollout_baselines", check_frozen_test_multistep_and_baselines),
        ("calibration_and_uncertainty_grow_with_horizon", check_calibration_and_uncertainty_growth),
        ("action_distribution_shift_inflates_uncertainty", check_action_distribution_shift_changes_uncertainty),
        ("belief_uncertainty_changes_execution", check_belief_updates_change_execution_disposition),
        ("ensemble_checkpoint_and_training_reproduce", check_checkpoint_roundtrip_and_reproducibility),
        ("malformed_probabilistic_artifacts_fail_closed", check_malformed_probabilistic_artifacts_fail_closed),
    )
    results = [run_case(name, function) for name, function in checks]
    report = {
        "schema_version": "1.0",
        "round": "09",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "hypothesis": "Bootstrap residual dynamics plus validation-only conformal scaling can provide useful multi-step predictions and decision-relevant uncertainty.",
        "checks": [result.to_dict() for result in results],
        "summary": {"passed": sum(result.passed for result in results), "total": len(results)},
        "claim_boundary": "Multi-step and calibrated uncertainty evidence in one synthetic planar distribution, plus controlled action covariate shift; no broad OOD, learned perception, embodiment transfer, or hardware claim.",
    }
    EVIDENCE_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for result in results:
        print(f"{'PASS' if result.passed else 'FAIL'} {result.name}{'' if result.error is None else ': ' + result.error}")
    print(f"ROUND_09: {report['summary']['passed']}/{report['summary']['total']} PASS")
    print(f"EVIDENCE: {EVIDENCE_PATH}")
    print(f"CHECKPOINT: {CHECKPOINT_PATH}")
    return 0 if all(result.passed for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
