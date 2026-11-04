"""Round 02 Gauntlet harness for grounded quantities and transitions."""

from __future__ import annotations

import json
import sys
import traceback
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from math import sqrt
from pathlib import Path
from typing import Any, Callable


WORLD_MODEL_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = WORLD_MODEL_ROOT.parent
if str(WORLD_MODEL_ROOT) not in sys.path:
    sys.path.insert(0, str(WORLD_MODEL_ROOT))

from src import (  # noqa: E402
    Action,
    Constraint,
    ConstraintKind,
    ContractValidationError,
    DecisionStatus,
    Dimension,
    Entity,
    KinematicTransitionModel,
    Quantity,
    State,
)
from src.grounding import position_from_result  # noqa: E402


@dataclass
class CaseResult:
    name: str
    passed: bool
    evidence: dict[str, Any]
    error: str | None = None


def quantity(
    name: str,
    value: float | tuple[float, ...],
    unit: str,
    dimension: Dimension,
    *,
    frame: str | None = None,
    uncertainty_std: float | None = None,
) -> Quantity:
    return Quantity(
        name=name,
        value=value,
        unit=unit,
        dimension=dimension,
        frame=frame,
        uncertainty_std=uncertainty_std,
    )


def box_constraint(
    constraint_id: str,
    constraint_type: str,
    minimum: tuple[float, float],
    maximum: tuple[float, float],
) -> Constraint:
    return Constraint(
        constraint_id=constraint_id,
        kind=ConstraintKind.SAFETY,
        description=f"{constraint_type} in the world frame",
        parameters={
            "constraint_type": constraint_type,
            "minimum": quantity(
                "minimum", minimum, "m", Dimension.LENGTH, frame="world"
            ),
            "maximum": quantity(
                "maximum", maximum, "m", Dimension.LENGTH, frame="world"
            ),
        },
    )


def max_speed_constraint(maximum_m_s: float) -> Constraint:
    return Constraint(
        constraint_id="maximum-speed",
        kind=ConstraintKind.SAFETY,
        description="Maximum allowed action speed",
        parameters={
            "constraint_type": "max_speed",
            "maximum": quantity(
                "maximum_speed", maximum_m_s, "m/s", Dimension.VELOCITY
            ),
        },
    )


def make_state(
    *,
    position_m: tuple[float, float] = (0.0, 0.0),
    uncertainty_m: float | None = None,
    constraints: tuple[Constraint, ...] = (),
    include_position: bool = True,
) -> State:
    robot = Entity(
        entity_id="robot-01",
        entity_type="robot",
        properties={"control_mode": "Cartesian velocity"},
        capabilities=("translate",),
    )
    properties: dict[str, Any] = {
        "mass": quantity("object_mass", 0.5, "kg", Dimension.MASS),
    }
    if include_position:
        properties["position"] = quantity(
            "object_position",
            position_m,
            "m",
            Dimension.LENGTH,
            frame="world",
            uncertainty_std=uncertainty_m,
        )
    block = Entity(
        entity_id="block-01",
        entity_type="rigid_object",
        properties=properties,
    )
    return State(
        state_id="grounding-state",
        timestamp=0.0,
        entities=(robot, block),
        relations=(),
        quantities={
            "control_period": quantity(
                "control_period", 50.0, "ms", Dimension.TIME
            )
        },
        constraints=constraints,
        actor_ids=(robot.entity_id,),
        provenance=("round-02-fixture",),
    )


def velocity_action(
    speed_x: float,
    duration_s: float = 1.0,
    *,
    speed_unit: str = "m/s",
) -> Action:
    return Action(
        action_id=f"translate-{speed_x}-{speed_unit}-{duration_s}",
        actor_id="robot-01",
        verb="translate",
        target_ids=("block-01",),
        parameters={
            "velocity": quantity(
                "command_velocity",
                (speed_x, 0.0),
                speed_unit,
                Dimension.VELOCITY,
                frame="world",
            ),
            "duration": quantity(
                "command_duration", duration_s, "s", Dimension.TIME
            ),
        },
    )


def check_quantity_validation() -> dict[str, Any]:
    one_meter = quantity(
        "position", (1.0, 0.0), "m", Dimension.LENGTH, frame="world"
    )
    hundred_centimeters = quantity(
        "position", (100.0, 0.0), "cm", Dimension.LENGTH, frame="world"
    )
    one_meter.require_compatible(hundred_centimeters)
    assert one_meter.si_value() == hundred_centimeters.si_value()
    restored = Quantity.from_dict(json.loads(json.dumps(hundred_centimeters.to_dict())))
    assert restored == hundred_centimeters
    grounded_state = make_state(position_m=(0.25, -0.5))
    restored_state = State.from_dict(
        json.loads(json.dumps(grounded_state.to_dict(), allow_nan=False))
    )
    assert restored_state == grounded_state
    assert isinstance(restored_state.entities[1].properties["position"], Quantity)

    rejected: list[str] = []
    invalid_builders: tuple[tuple[str, Callable[[], Quantity]], ...] = (
        (
            "dimension-unit mismatch",
            lambda: quantity("mass", 1.0, "m", Dimension.MASS),
        ),
        (
            "vector without frame",
            lambda: quantity("position", (1.0, 2.0), "m", Dimension.LENGTH),
        ),
        (
            "unknown unit",
            lambda: quantity("position", 1.0, "pixels", Dimension.LENGTH),
        ),
        (
            "non-finite value",
            lambda: quantity("position", float("nan"), "m", Dimension.LENGTH),
        ),
        (
            "negative uncertainty",
            lambda: quantity(
                "position", 1.0, "m", Dimension.LENGTH, uncertainty_std=-0.1
            ),
        ),
    )
    for label, builder in invalid_builders:
        try:
            builder()
        except ContractValidationError:
            rejected.append(label)
        else:
            raise AssertionError(f"invalid quantity accepted: {label}")
    return {
        "unit_invariance": {
            "one_meter_si": one_meter.si_value(),
            "hundred_centimeters_si": hundred_centimeters.si_value(),
        },
        "serialization_round_trip": restored.to_dict(),
        "nested_state_round_trip": restored_state.to_dict(),
        "rejected": rejected,
    }


def check_action_conditioning() -> dict[str, Any]:
    model = KinematicTransitionModel()
    state = make_state()
    slow = model.predict(state, velocity_action(0.1))
    fast = model.predict(state, velocity_action(0.25))
    slow_position = position_from_result(slow, "block-01")
    fast_position = position_from_result(fast, "block-01")
    assert slow.status is DecisionStatus.ALLOWED
    assert fast.status is DecisionStatus.ALLOWED
    assert slow_position == (0.1, 0.0)
    assert fast_position == (0.25, 0.0)
    assert slow_position != fast_position

    centimeters = model.predict(state, velocity_action(10.0, speed_unit="cm/s"))
    centimeter_position = position_from_result(centimeters, "block-01")
    assert centimeter_position == slow_position
    return {
        "slow_position_si_m": slow_position,
        "fast_position_si_m": fast_position,
        "equivalent_cm_per_s_position_si_m": centimeter_position,
        "equation": "x_next = x + velocity * duration",
    }


def check_constraint_effect() -> dict[str, Any]:
    model = KinematicTransitionModel()
    action = velocity_action(0.2)
    allowed_state = make_state(
        constraints=(box_constraint("workspace", "workspace_box", (-1.0, -1.0), (1.0, 1.0)),)
    )
    forbidden_state = replace(
        allowed_state,
        constraints=(box_constraint("hazard", "forbidden_box", (0.15, -0.1), (0.3, 0.1)),),
    )
    speed_limited_state = replace(
        allowed_state,
        constraints=(max_speed_constraint(0.1),),
    )
    allowed = model.predict(allowed_state, action)
    forbidden = model.predict(forbidden_state, action)
    speed_limited = model.predict(speed_limited_state, action)
    assert allowed.status is DecisionStatus.ALLOWED
    assert forbidden.status is DecisionStatus.UNSAFE
    assert speed_limited.status is DecisionStatus.UNSAFE
    assert forbidden.transition is not None
    assert forbidden.transition.violated_constraint_ids == ("hazard",)
    return {
        "same_state_and_action": True,
        "workspace_result": allowed.to_dict(),
        "forbidden_region_result": forbidden.to_dict(),
        "speed_limit_result": speed_limited.to_dict(),
    }


def check_uncertainty_effect() -> dict[str, Any]:
    model = KinematicTransitionModel()
    hazard = box_constraint("hazard", "forbidden_box", (0.5, -0.1), (0.7, 0.1))
    action = velocity_action(0.0, duration_s=1.0)
    known = model.predict(
        make_state(position_m=(0.45, 0.0), constraints=(hazard,)), action
    )
    noisy = model.predict(
        make_state(
            position_m=(0.45, 0.0),
            uncertainty_m=0.06,
            constraints=(hazard,),
        ),
        action,
    )
    missing = model.predict(
        make_state(include_position=False, constraints=(hazard,)), action
    )
    assert known.status is DecisionStatus.ALLOWED
    assert noisy.status is DecisionStatus.UNCERTAIN
    assert noisy.confidence < known.confidence
    assert noisy.uncertainties
    assert missing.status is DecisionStatus.BLOCKED
    assert missing.transition is None
    assert missing.uncertainties[0].kind is not None
    return {
        "known": known.to_dict(),
        "noisy": noisy.to_dict(),
        "missing": missing.to_dict(),
        "decision_changed": known.status.value != noisy.status.value,
    }


def rmse(predictions: list[tuple[float, float]], targets: list[tuple[float, float]]) -> float:
    squared = [
        sum((predicted - target) ** 2 for predicted, target in zip(p, t, strict=True))
        for p, t in zip(predictions, targets, strict=True)
    ]
    return sqrt(sum(squared) / len(squared))


def check_naive_baseline() -> dict[str, Any]:
    model = KinematicTransitionModel()
    cases = (
        ((0.0, 0.0), 0.10, 0.5),
        ((0.2, -0.1), -0.15, 1.0),
        ((-0.4, 0.3), 0.25, 0.2),
        ((0.8, -0.5), -0.05, 2.0),
        ((-0.2, -0.2), 0.30, 0.75),
    )
    model_predictions: list[tuple[float, float]] = []
    baseline_predictions: list[tuple[float, float]] = []
    targets: list[tuple[float, float]] = []
    traces: list[dict[str, Any]] = []
    for initial, velocity, duration in cases:
        state = make_state(position_m=initial)
        action = velocity_action(velocity, duration)
        result = model.predict(state, action)
        prediction = position_from_result(result, "block-01")
        expected = (initial[0] + velocity * duration, initial[1])
        model_predictions.append(prediction)
        baseline_predictions.append(initial)  # naive persistence/no-change baseline
        targets.append(expected)
        traces.append(
            {
                "initial_m": initial,
                "velocity_m_s": velocity,
                "duration_s": duration,
                "expected_m": expected,
                "model_m": prediction,
                "persistence_baseline_m": initial,
            }
        )
    model_rmse = rmse(model_predictions, targets)
    baseline_rmse = rmse(baseline_predictions, targets)
    assert model_rmse < 1e-12
    assert baseline_rmse > 0.0
    assert model_rmse < baseline_rmse
    return {
        "metric": "2D position RMSE in meters",
        "ground_truth_rule": "x_next = x + velocity * duration",
        "model_rmse_m": model_rmse,
        "persistence_baseline_rmse_m": baseline_rmse,
        "cases": traces,
        "claim_boundary": (
            "This is a deterministic fixture and baseline seed, not evidence of "
            "learned dynamics or general physical prediction."
        ),
    }


def check_unsupported_semantics_block() -> dict[str, Any]:
    model = KinematicTransitionModel()
    malformed_action = Action(
        action_id="untyped-action",
        actor_id="robot-01",
        verb="translate",
        target_ids=("block-01",),
        parameters={"velocity": [0.1, 0.0], "duration": 1.0},
    )
    result = model.predict(make_state(), malformed_action)
    assert result.status is DecisionStatus.BLOCKED
    assert result.transition is None
    assert result.confidence == 0.0
    return result.to_dict()


def run_case(name: str, function: Callable[[], dict[str, Any]]) -> CaseResult:
    try:
        return CaseResult(name=name, passed=True, evidence=function())
    except Exception as error:
        return CaseResult(
            name=name,
            passed=False,
            evidence={},
            error="".join(traceback.format_exception_only(type(error), error)).strip(),
        )


def main() -> int:
    checks: tuple[tuple[str, Callable[[], dict[str, Any]]], ...] = (
        ("quantity_and_unit_validation", check_quantity_validation),
        ("action_conditioned_transition", check_action_conditioning),
        ("constraint_changes_status", check_constraint_effect),
        ("uncertainty_changes_decision", check_uncertainty_effect),
        ("naive_persistence_baseline", check_naive_baseline),
        ("untyped_action_is_blocked", check_unsupported_semantics_block),
    )
    results = [run_case(name, function) for name, function in checks]
    passed = all(result.passed for result in results)
    evidence = {
        "round": "02",
        "name": "Grounded Quantities And Constraints",
        "generated_at": datetime.now(UTC).isoformat(),
        "python_version": sys.version,
        "command": "python worldmodel/experiments/02_grounding_harness.py",
        "status": "PASS" if passed else "FAIL",
        "claim_strength": "measured" if passed else "represented",
        "checks": [
            {
                "name": result.name,
                "passed": result.passed,
                "evidence": result.evidence,
                "error": result.error,
            }
            for result in results
        ],
        "summary": {
            "passed": sum(result.passed for result in results),
            "failed": sum(not result.passed for result in results),
            "total": len(results),
        },
        "proves": [
            "supported physical quantities carry validated units and dimensions",
            "unit conversion produces invariant SI transition results",
            "action velocity and duration change the predicted state",
            "active constraints change allowed, unsafe, or uncertain status",
            "measurement uncertainty changes confidence and a safety decision",
            "missing grounded state blocks prediction instead of being guessed",
            "the deterministic kinematic estimator beats persistence on declared fixtures",
        ],
        "does_not_prove": [
            "learned dynamics or representation learning",
            "general rigid-body or contact physics",
            "force, mass, friction, compliance, or actuator modeling",
            "multi-step planning or policy optimization",
            "real robot accuracy or simulator transfer",
            "frontier comparability",
        ],
    }
    path = WORLD_MODEL_ROOT / "data" / "round-02-grounding.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"ROUND_02_STATUS: {evidence['status']}")
    print(f"checks: {evidence['summary']}")
    print(f"evidence: {path.relative_to(REPOSITORY_ROOT)}")
    for result in results:
        print(f"- {'PASS' if result.passed else 'FAIL'}: {result.name}")
        if result.error:
            print(f"  {result.error}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
