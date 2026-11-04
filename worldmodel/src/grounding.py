"""Minimal mathematical grounding for Round 02.

The implementation is deliberately small: unit-aware quantities, conservative
constraint evaluation, and a deterministic kinematic transition estimate. It
is not a general physics engine, planner, controller, or learned model.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from math import isfinite, sqrt
from typing import Any, Mapping, Sequence

from .contracts import (
    Action,
    Constraint,
    Contract,
    ContractValidationError,
    Entity,
    State,
    Transition,
    Uncertainty,
    UncertaintyKind,
)


class Dimension(str, Enum):
    DIMENSIONLESS = "dimensionless"
    LENGTH = "length"
    TIME = "time"
    VELOCITY = "velocity"
    MASS = "mass"
    FORCE = "force"
    ANGLE = "angle"


class DecisionStatus(str, Enum):
    ALLOWED = "allowed"
    UNSAFE = "unsafe"
    BLOCKED = "blocked"
    UNCERTAIN = "uncertain"


@dataclass(frozen=True, slots=True)
class UnitDefinition:
    symbol: str
    dimension: Dimension
    scale_to_si: float


UNIT_DEFINITIONS: dict[str, UnitDefinition] = {
    "1": UnitDefinition("1", Dimension.DIMENSIONLESS, 1.0),
    "m": UnitDefinition("m", Dimension.LENGTH, 1.0),
    "cm": UnitDefinition("cm", Dimension.LENGTH, 0.01),
    "mm": UnitDefinition("mm", Dimension.LENGTH, 0.001),
    "s": UnitDefinition("s", Dimension.TIME, 1.0),
    "ms": UnitDefinition("ms", Dimension.TIME, 0.001),
    "m/s": UnitDefinition("m/s", Dimension.VELOCITY, 1.0),
    "cm/s": UnitDefinition("cm/s", Dimension.VELOCITY, 0.01),
    "kg": UnitDefinition("kg", Dimension.MASS, 1.0),
    "g": UnitDefinition("g", Dimension.MASS, 0.001),
    "N": UnitDefinition("N", Dimension.FORCE, 1.0),
    "rad": UnitDefinition("rad", Dimension.ANGLE, 1.0),
    "deg": UnitDefinition("deg", Dimension.ANGLE, 0.017453292519943295),
}


def _finite_number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ContractValidationError(f"{name} must be numeric")
    converted = float(value)
    if not isfinite(converted):
        raise ContractValidationError(f"{name} must be finite")
    return converted


@dataclass(frozen=True, slots=True)
class Quantity(Contract):
    """A scalar or vector measurement with explicit dimension and unit."""

    name: str
    value: float | tuple[float, ...]
    unit: str
    dimension: Dimension | str
    frame: str | None = None
    uncertainty_std: float | None = None
    meaning: str | None = None

    def __post_init__(self) -> None:
        super(Quantity, self).__post_init__()
        if not isinstance(self.name, str) or not self.name.strip():
            raise ContractValidationError("quantity name must be a non-empty string")
        try:
            dimension = Dimension(self.dimension)
        except ValueError as error:
            raise ContractValidationError(f"unsupported dimension: {self.dimension!r}") from error
        object.__setattr__(self, "dimension", dimension)
        definition = UNIT_DEFINITIONS.get(self.unit)
        if definition is None:
            raise ContractValidationError(f"unsupported unit: {self.unit!r}")
        if definition.dimension is not dimension:
            raise ContractValidationError(
                f"unit {self.unit!r} has dimension {definition.dimension.value!r}, "
                f"not {dimension.value!r}"
            )
        raw_value = self.value
        if isinstance(raw_value, list):
            raw_value = tuple(raw_value)
            object.__setattr__(self, "value", raw_value)
        if isinstance(raw_value, tuple):
            if not raw_value:
                raise ContractValidationError("quantity vector must not be empty")
            normalized = tuple(
                _finite_number(item, f"{self.name}.value") for item in raw_value
            )
            object.__setattr__(self, "value", normalized)
            if self.frame is None or not self.frame.strip():
                raise ContractValidationError("vector quantities require a reference frame")
        else:
            object.__setattr__(self, "value", _finite_number(raw_value, self.name))
        if self.frame is not None and not self.frame.strip():
            raise ContractValidationError("frame must be non-empty when provided")
        if self.uncertainty_std is not None:
            uncertainty = _finite_number(self.uncertainty_std, "uncertainty_std")
            if uncertainty < 0.0:
                raise ContractValidationError("uncertainty_std must be non-negative")
            object.__setattr__(self, "uncertainty_std", uncertainty)
        if self.meaning is not None and not self.meaning.strip():
            raise ContractValidationError("meaning must be non-empty when provided")

    @property
    def is_vector(self) -> bool:
        return isinstance(self.value, tuple)

    def si_value(self) -> float | tuple[float, ...]:
        scale = UNIT_DEFINITIONS[self.unit].scale_to_si
        if isinstance(self.value, tuple):
            return tuple(component * scale for component in self.value)
        return self.value * scale

    def si_uncertainty(self) -> float:
        if self.uncertainty_std is None:
            return 0.0
        return self.uncertainty_std * UNIT_DEFINITIONS[self.unit].scale_to_si

    def require_compatible(self, other: "Quantity") -> None:
        if self.dimension is not other.dimension:
            raise ContractValidationError(
                f"quantity dimensions differ: {self.dimension.value} and {other.dimension.value}"
            )
        if self.is_vector != other.is_vector:
            raise ContractValidationError("scalar and vector quantities are incompatible")
        if self.is_vector:
            if len(self.value) != len(other.value):
                raise ContractValidationError("quantity vector lengths differ")
            if self.frame != other.frame:
                raise ContractValidationError(
                    f"quantity frames differ: {self.frame!r} and {other.frame!r}"
                )


@dataclass(frozen=True, slots=True)
class ConstraintEvaluation:
    constraint_id: str
    status: DecisionStatus
    margin_si: float | None
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "constraint_id": self.constraint_id,
            "status": self.status.value,
            "margin_si": self.margin_si,
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True)
class GroundedTransitionResult:
    status: DecisionStatus
    confidence: float
    transition: Transition | None
    evaluations: tuple[ConstraintEvaluation, ...]
    uncertainties: tuple[Uncertainty, ...]
    trace: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "confidence": self.confidence,
            "transition": None if self.transition is None else self.transition.to_dict(),
            "evaluations": [item.to_dict() for item in self.evaluations],
            "uncertainties": [item.to_dict() for item in self.uncertainties],
            "trace": list(self.trace),
        }


def _as_vector_si(quantity: Quantity, dimension: Dimension, name: str) -> tuple[float, ...]:
    if quantity.dimension is not dimension or not quantity.is_vector:
        raise ContractValidationError(
            f"{name} must be a vector quantity with dimension {dimension.value}"
        )
    value = quantity.si_value()
    assert isinstance(value, tuple)
    return value


def _as_scalar_si(quantity: Quantity, dimension: Dimension, name: str) -> float:
    if quantity.dimension is not dimension or quantity.is_vector:
        raise ContractValidationError(
            f"{name} must be a scalar quantity with dimension {dimension.value}"
        )
    value = quantity.si_value()
    assert isinstance(value, float)
    return value


def _quantity_parameter(parameters: Mapping[str, Any], name: str) -> Quantity:
    value = parameters.get(name)
    if not isinstance(value, Quantity):
        raise ContractValidationError(f"action parameter {name!r} must be a Quantity")
    return value


class ConstraintEvaluator:
    """Evaluate supported, explicitly typed constraints conservatively."""

    def evaluate(
        self,
        constraint: Constraint,
        *,
        predicted_position_si: tuple[float, ...],
        position_uncertainty_si: float,
        speed_si: float,
        frame: str,
    ) -> ConstraintEvaluation:
        if not constraint.active:
            return ConstraintEvaluation(
                constraint.constraint_id,
                DecisionStatus.ALLOWED,
                None,
                "constraint is inactive",
            )
        constraint_type = constraint.parameters.get("constraint_type")
        if constraint_type == "max_speed":
            maximum = constraint.parameters.get("maximum")
            if not isinstance(maximum, Quantity):
                raise ContractValidationError("max_speed maximum must be a Quantity")
            maximum_si = _as_scalar_si(maximum, Dimension.VELOCITY, "maximum")
            margin = maximum_si - speed_si
            status = DecisionStatus.ALLOWED if margin >= 0.0 else DecisionStatus.UNSAFE
            return ConstraintEvaluation(
                constraint.constraint_id,
                status,
                margin,
                f"speed={speed_si:.6g} m/s, maximum={maximum_si:.6g} m/s",
            )
        if constraint_type in {"workspace_box", "forbidden_box"}:
            lower = constraint.parameters.get("minimum")
            upper = constraint.parameters.get("maximum")
            if not isinstance(lower, Quantity) or not isinstance(upper, Quantity):
                raise ContractValidationError("box limits must be Quantity contracts")
            lower.require_compatible(upper)
            if lower.frame != frame:
                raise ContractValidationError(
                    f"constraint frame {lower.frame!r} does not match state frame {frame!r}"
                )
            lower_si = _as_vector_si(lower, Dimension.LENGTH, "minimum")
            upper_si = _as_vector_si(upper, Dimension.LENGTH, "maximum")
            if len(lower_si) != len(predicted_position_si):
                raise ContractValidationError("constraint and state dimensions differ")
            if any(low > high for low, high in zip(lower_si, upper_si, strict=True)):
                raise ContractValidationError("box minimum must not exceed maximum")

            if constraint_type == "workspace_box":
                nominal_margin = min(
                    min(value - low, high - value)
                    for value, low, high in zip(
                        predicted_position_si, lower_si, upper_si, strict=True
                    )
                )
                if nominal_margin < 0.0:
                    status = DecisionStatus.UNSAFE
                elif nominal_margin < position_uncertainty_si:
                    status = DecisionStatus.UNCERTAIN
                else:
                    status = DecisionStatus.ALLOWED
                return ConstraintEvaluation(
                    constraint.constraint_id,
                    status,
                    nominal_margin - position_uncertainty_si,
                    "predicted position checked against workspace with uncertainty radius",
                )

            inside_nominal = all(
                low <= value <= high
                for value, low, high in zip(
                    predicted_position_si, lower_si, upper_si, strict=True
                )
            )
            distance_to_box = sqrt(
                sum(
                    (low - value if value < low else value - high if value > high else 0.0)
                    ** 2
                    for value, low, high in zip(
                        predicted_position_si, lower_si, upper_si, strict=True
                    )
                )
            )
            if inside_nominal:
                status = DecisionStatus.UNSAFE
                margin = -position_uncertainty_si
            elif distance_to_box <= position_uncertainty_si:
                status = DecisionStatus.UNCERTAIN
                margin = distance_to_box - position_uncertainty_si
            else:
                status = DecisionStatus.ALLOWED
                margin = distance_to_box - position_uncertainty_si
            return ConstraintEvaluation(
                constraint.constraint_id,
                status,
                margin,
                "predicted position checked against forbidden region with uncertainty radius",
            )
        raise ContractValidationError(
            f"unsupported constraint_type: {constraint_type!r}"
        )


class KinematicTransitionModel:
    """Predict a single target's position using displacement or velocity-time.

    This is a transparent analytical baseline for later learned dynamics. It
    does not model mass, force, friction, contact, deformation, or actuation.
    """

    def __init__(self, evaluator: ConstraintEvaluator | None = None) -> None:
        self._evaluator = evaluator or ConstraintEvaluator()

    def predict(self, state: State, action: Action) -> GroundedTransitionResult:
        entities = {entity.entity_id: entity for entity in state.entities}
        if action.actor_id not in entities:
            return self._blocked("action actor is not present in state", action.actor_id)
        if len(action.target_ids) != 1 or action.target_ids[0] not in entities:
            return self._blocked("exactly one known target is required", "action.target_ids")
        target = entities[action.target_ids[0]]
        position = target.properties.get("position")
        if not isinstance(position, Quantity):
            return self._blocked(
                "target position is missing or not a grounded Quantity",
                f"{target.entity_id}.position",
            )
        try:
            position_si = _as_vector_si(position, Dimension.LENGTH, "position")
            displacement_si, duration_si, speed_si, action_trace = self._action_effect(
                action, position
            )
        except ContractValidationError as error:
            return self._blocked(str(error), f"action.{action.action_id}")
        if len(position_si) != len(displacement_si):
            return self._blocked(
                "position and action vector dimensions differ", action.action_id
            )
        predicted_position_si = tuple(
            current + delta
            for current, delta in zip(position_si, displacement_si, strict=True)
        )
        position_uncertainty_si = position.si_uncertainty()

        try:
            evaluations = tuple(
                self._evaluator.evaluate(
                    constraint,
                    predicted_position_si=predicted_position_si,
                    position_uncertainty_si=position_uncertainty_si,
                    speed_si=speed_si,
                    frame=position.frame or "",
                )
                for constraint in state.constraints
            )
        except ContractValidationError as error:
            return self._blocked(str(error), "state.constraints")

        statuses = {evaluation.status for evaluation in evaluations}
        if DecisionStatus.UNSAFE in statuses:
            status = DecisionStatus.UNSAFE
        elif DecisionStatus.UNCERTAIN in statuses:
            status = DecisionStatus.UNCERTAIN
        else:
            status = DecisionStatus.ALLOWED

        uncertainty_records: tuple[Uncertainty, ...] = ()
        if position_uncertainty_si > 0.0:
            uncertainty_records = (
                Uncertainty(
                    kind=UncertaintyKind.ALEATORIC,
                    target=f"{target.entity_id}.position",
                    confidence=max(0.0, min(1.0, 1.0 - position_uncertainty_si / 0.1)),
                    description=(
                        f"Position uncertainty radius is {position_uncertainty_si:.6g} m."
                    ),
                    source="structured-state",
                ),
            )
        confidence = max(0.0, 1.0 - min(0.8, position_uncertainty_si / 0.1))
        if status is DecisionStatus.UNCERTAIN:
            confidence = min(confidence, 0.5)

        predicted_quantity = Quantity(
            name=position.name,
            value=predicted_position_si,
            unit="m",
            dimension=Dimension.LENGTH,
            frame=position.frame,
            uncertainty_std=position_uncertainty_si,
            meaning=position.meaning,
        )
        predicted_target = replace(
            target,
            properties={**target.properties, "position": predicted_quantity},
        )
        predicted_entities = tuple(
            predicted_target if entity.entity_id == target.entity_id else entity
            for entity in state.entities
        )
        predicted_state = replace(
            state,
            state_id=f"{state.state_id}:after:{action.action_id}",
            timestamp=state.timestamp + duration_si,
            entities=predicted_entities,
            uncertainties=(*state.uncertainties, *uncertainty_records),
        )
        violated = tuple(
            evaluation.constraint_id
            for evaluation in evaluations
            if evaluation.status is DecisionStatus.UNSAFE
        )
        transition = Transition(
            transition_id=f"transition:{state.state_id}:{action.action_id}",
            prior_state=state,
            action=action,
            predicted_next_state=predicted_state,
            changed_entities=(target.entity_id,),
            changed_quantities={
                f"{target.entity_id}.position": {
                    "before": position.to_dict(),
                    "after": predicted_quantity.to_dict(),
                    "delta_si_m": list(displacement_si),
                }
            },
            confidence=confidence,
            uncertainty_changes=uncertainty_records,
            violated_constraint_ids=violated,
            explanation=(
                "Applied deterministic x_next = x + delta_x kinematics.",
                action_trace,
                "Evaluated active constraints against the predicted state.",
            ),
        )
        return GroundedTransitionResult(
            status=status,
            confidence=confidence,
            transition=transition,
            evaluations=evaluations,
            uncertainties=uncertainty_records,
            trace=(
                f"position_si={position_si}",
                f"displacement_si={displacement_si}",
                f"predicted_position_si={predicted_position_si}",
                f"position_uncertainty_si={position_uncertainty_si}",
            ),
        )

    def _action_effect(
        self, action: Action, position: Quantity
    ) -> tuple[tuple[float, ...], float, float, str]:
        if "displacement" in action.parameters:
            displacement = _quantity_parameter(action.parameters, "displacement")
            position.require_compatible(displacement)
            displacement_si = _as_vector_si(
                displacement, Dimension.LENGTH, "displacement"
            )
            duration = _quantity_parameter(action.parameters, "duration")
            duration_si = _as_scalar_si(duration, Dimension.TIME, "duration")
            if duration_si <= 0.0:
                raise ContractValidationError("duration must be positive")
            speed_si = sqrt(sum(value * value for value in displacement_si)) / duration_si
            return (
                displacement_si,
                duration_si,
                speed_si,
                "Derived speed from displacement magnitude divided by duration.",
            )
        velocity = _quantity_parameter(action.parameters, "velocity")
        duration = _quantity_parameter(action.parameters, "duration")
        velocity_si = _as_vector_si(velocity, Dimension.VELOCITY, "velocity")
        if velocity.frame != position.frame:
            raise ContractValidationError("velocity and position frames must match")
        duration_si = _as_scalar_si(duration, Dimension.TIME, "duration")
        if duration_si <= 0.0:
            raise ContractValidationError("duration must be positive")
        displacement_si = tuple(value * duration_si for value in velocity_si)
        speed_si = sqrt(sum(value * value for value in velocity_si))
        return (
            displacement_si,
            duration_si,
            speed_si,
            "Applied displacement = velocity * duration.",
        )

    @staticmethod
    def _blocked(reason: str, target: str) -> GroundedTransitionResult:
        uncertainty = Uncertainty(
            kind=UncertaintyKind.MISSING,
            target=target,
            confidence=0.0,
            description=reason,
            source="kinematic-transition-model",
        )
        return GroundedTransitionResult(
            status=DecisionStatus.BLOCKED,
            confidence=0.0,
            transition=None,
            evaluations=(),
            uncertainties=(uncertainty,),
            trace=(reason,),
        )


def position_from_result(result: GroundedTransitionResult, entity_id: str) -> tuple[float, ...]:
    if result.transition is None:
        raise ContractValidationError("result has no transition")
    entity = next(
        item
        for item in result.transition.predicted_next_state.entities
        if item.entity_id == entity_id
    )
    position = entity.properties.get("position")
    if not isinstance(position, Quantity):
        raise ContractValidationError("predicted entity has no grounded position")
    value = position.si_value()
    if not isinstance(value, tuple):
        raise ContractValidationError("predicted position is not a vector")
    return value

