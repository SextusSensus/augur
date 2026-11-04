"""Structured physical and virtual boundary adapters for Round 04.

Adapters parse, validate, convert units, and construct canonical contracts.
They intentionally contain no state prediction, constraint evaluation,
candidate scoring, planning, policy, or learning behavior.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any, Mapping, Sequence

from .contracts import (
    Action,
    Adapter,
    Constraint,
    ConstraintKind,
    ContractValidationError,
    Entity,
    Observation,
    State,
    Task,
    TaskStatus,
    Uncertainty,
    UncertaintyKind,
)
from .grounding import Dimension, Quantity


ADAPTER_SCHEMA_VERSION = "1.0"


class AdapterMappingError(ContractValidationError):
    """Raised when an external payload cannot be mapped without guessing."""


def _mapping(value: Any, path: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise AdapterMappingError(f"{path} must be a mapping")
    return value


def _text(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AdapterMappingError(f"{path} must be a non-empty string")
    return value


def _number(value: Any, path: str, *, nonnegative: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise AdapterMappingError(f"{path} must be numeric")
    result = float(value)
    if not isfinite(result):
        raise AdapterMappingError(f"{path} must be finite")
    if nonnegative and result < 0.0:
        raise AdapterMappingError(f"{path} must be non-negative")
    return result


def _vector(value: Any, path: str, *, length: int = 2) -> tuple[float, ...]:
    if not isinstance(value, (list, tuple)) or len(value) != length:
        raise AdapterMappingError(f"{path} must contain exactly {length} numbers")
    return tuple(_number(component, f"{path}[{index}]") for index, component in enumerate(value))


def _probability(value: Any, path: str) -> float:
    result = _number(value, path)
    if not 0.0 <= result <= 1.0:
        raise AdapterMappingError(f"{path} must be in [0, 1]")
    return result


@dataclass(frozen=True, slots=True)
class AdaptedTaskContext:
    adapter: Adapter
    observation: Observation
    state: State
    task: Task

    def to_dict(self) -> dict[str, Any]:
        return {
            "adapter": self.adapter.to_dict(),
            "observation": self.observation.to_dict(),
            "state": self.state.to_dict(),
            "task": self.task.to_dict(),
        }


class StructuredAdapter:
    """Shared construction helpers; subclasses own external field mapping only."""

    adapter_id: str
    adapter_kind: str

    @property
    def descriptor(self) -> Adapter:
        return Adapter(
            adapter_id=self.adapter_id,
            adapter_kind=self.adapter_kind,
            adapter_version=ADAPTER_SCHEMA_VERSION,
            input_contracts=(f"{self.adapter_kind}_structured_payload",),
            output_contracts=("Observation", "State", "Task", "Action"),
            metadata={
                "reasoning_owner": "worldmodel core",
                "adapter_operations": [
                    "schema validation",
                    "unit conversion",
                    "contract construction",
                    "external action packaging",
                ],
            },
        )

    def _context(
        self,
        *,
        source: str,
        environment: str,
        timestamp_s: float,
        confidence: float,
        actor_id: str,
        object_id: str,
        position_m: tuple[float, float],
        position_uncertainty_m: float,
        forbidden_minimum_m: tuple[float, float],
        forbidden_maximum_m: tuple[float, float],
        target_m: tuple[float, float],
        tolerance_m: float,
        source_metadata: Mapping[str, Any],
    ) -> AdaptedTaskContext:
        actor = Entity(
            entity_id=actor_id,
            entity_type="embodied_actor",
            properties={},
            capabilities=("translate",),
        )
        position = Quantity(
            name="object_position",
            value=position_m,
            unit="m",
            dimension=Dimension.LENGTH,
            frame="world",
            uncertainty_std=position_uncertainty_m,
            meaning="Canonical 2D object position",
        )
        target_object = Entity(
            entity_id=object_id,
            entity_type="movable_object",
            properties={"position": position},
        )
        uncertainties: tuple[Uncertainty, ...] = ()
        if position_uncertainty_m > 0.0:
            uncertainties = (
                Uncertainty(
                    kind=UncertaintyKind.ALEATORIC,
                    target=f"{object_id}.position",
                    confidence=max(0.0, min(1.0, 1.0 - position_uncertainty_m / 0.1)),
                    description=(
                        f"Adapter-reported standard position uncertainty is "
                        f"{position_uncertainty_m:.6g} m."
                    ),
                    source=source,
                ),
            )
        metadata = {
            "adapter_id": self.adapter_id,
            "adapter_version": ADAPTER_SCHEMA_VERSION,
            "environment": environment,
            "source": source,
            "source_metadata": dict(source_metadata),
        }
        observation = Observation(
            observation_id=f"{self.adapter_id}:observation:{timestamp_s:.9f}",
            source=source,
            timestamp=timestamp_s,
            entities=(actor, target_object),
            quantities={"position": position},
            confidence=confidence,
            uncertainties=uncertainties,
            adapter_metadata=metadata,
        )
        safety_constraint = Constraint(
            constraint_id="forbidden-zone",
            kind=ConstraintKind.SAFETY,
            description="Canonical forbidden axis-aligned region.",
            parameters={
                "constraint_type": "forbidden_box",
                "minimum": Quantity(
                    name="forbidden_minimum",
                    value=forbidden_minimum_m,
                    unit="m",
                    dimension=Dimension.LENGTH,
                    frame="world",
                ),
                "maximum": Quantity(
                    name="forbidden_maximum",
                    value=forbidden_maximum_m,
                    unit="m",
                    dimension=Dimension.LENGTH,
                    frame="world",
                ),
            },
        )
        state = State(
            state_id=f"{self.adapter_id}:state:{timestamp_s:.9f}",
            timestamp=timestamp_s,
            entities=(actor, target_object),
            relations=(),
            quantities={},
            constraints=(safety_constraint,),
            actor_ids=(actor_id,),
            uncertainties=uncertainties,
            provenance=(observation.observation_id,),
        )
        task = Task(
            task_id=f"{self.adapter_id}:reposition-object",
            goal={
                "target_entity_id": object_id,
                "position": Quantity(
                    name="target_position",
                    value=target_m,
                    unit="m",
                    dimension=Dimension.LENGTH,
                    frame="world",
                ),
                "tolerance": Quantity(
                    name="target_tolerance",
                    value=tolerance_m,
                    unit="m",
                    dimension=Dimension.LENGTH,
                ),
            },
            success_criteria=("object is inside target tolerance",),
            failure_criteria=("no valid action remains",),
            safety_criteria=("object does not enter forbidden-zone",),
            actor_ids=(actor_id,),
            resource_ids=(object_id,),
            status=TaskStatus.INCOMPLETE,
            objective={"name": "canonical reposition objective"},
        )
        return AdaptedTaskContext(
            adapter=self.descriptor,
            observation=observation,
            state=state,
            task=task,
        )

    @staticmethod
    def _canonical_action(action: Action) -> tuple[tuple[float, ...], float]:
        displacement = action.parameters.get("displacement")
        duration = action.parameters.get("duration")
        if not isinstance(displacement, Quantity):
            raise AdapterMappingError("action displacement must be a Quantity")
        if displacement.dimension is not Dimension.LENGTH or not displacement.is_vector:
            raise AdapterMappingError("action displacement must be a length vector")
        if displacement.frame != "world":
            raise AdapterMappingError("action displacement must use the world frame")
        if not isinstance(duration, Quantity):
            raise AdapterMappingError("action duration must be a Quantity")
        if duration.dimension is not Dimension.TIME or duration.is_vector:
            raise AdapterMappingError("action duration must be scalar time")
        displacement_si = displacement.si_value()
        duration_si = duration.si_value()
        assert isinstance(displacement_si, tuple)
        assert isinstance(duration_si, float)
        if duration_si <= 0.0:
            raise AdapterMappingError("action duration must be positive")
        return displacement_si, duration_si


class StructuredPhysicalAdapter(StructuredAdapter):
    adapter_id = "structured-physical-v1"
    adapter_kind = "physical"

    def from_external(self, payload: Mapping[str, Any]) -> AdaptedTaskContext:
        root = _mapping(payload, "payload")
        packet = _mapping(root.get("sensor_packet"), "sensor_packet")
        safety = _mapping(root.get("safety_limits"), "safety_limits")
        task = _mapping(root.get("task"), "task")

        timestamp_ms = _number(
            packet.get("monotonic_time_ms"), "sensor_packet.monotonic_time_ms", nonnegative=True
        )
        uncertainty_mm = _number(
            packet.get("position_uncertainty_mm"),
            "sensor_packet.position_uncertainty_mm",
            nonnegative=True,
        )
        return self._context(
            source=_text(packet.get("source"), "sensor_packet.source"),
            environment=_text(root.get("hardware_id"), "hardware_id"),
            timestamp_s=timestamp_ms / 1000.0,
            confidence=_probability(packet.get("confidence"), "sensor_packet.confidence"),
            actor_id=_text(packet.get("robot_id"), "sensor_packet.robot_id"),
            object_id=_text(packet.get("tracked_object_id"), "sensor_packet.tracked_object_id"),
            position_m=tuple(
                component / 1000.0
                for component in _vector(
                    packet.get("object_position_mm"), "sensor_packet.object_position_mm"
                )
            ),
            position_uncertainty_m=uncertainty_mm / 1000.0,
            forbidden_minimum_m=tuple(
                component / 1000.0
                for component in _vector(
                    safety.get("forbidden_minimum_mm"),
                    "safety_limits.forbidden_minimum_mm",
                )
            ),
            forbidden_maximum_m=tuple(
                component / 1000.0
                for component in _vector(
                    safety.get("forbidden_maximum_mm"),
                    "safety_limits.forbidden_maximum_mm",
                )
            ),
            target_m=tuple(
                component / 1000.0
                for component in _vector(task.get("target_mm"), "task.target_mm")
            ),
            tolerance_m=_number(task.get("tolerance_mm"), "task.tolerance_mm", nonnegative=True)
            / 1000.0,
            source_metadata={
                "source_units": {"length": "mm", "time": "ms"},
                "sequence": _number(packet.get("sequence"), "sensor_packet.sequence", nonnegative=True),
                "hardware_id": root.get("hardware_id"),
            },
        )

    def to_external_action(self, action: Action) -> dict[str, Any]:
        displacement_si, duration_si = self._canonical_action(action)
        return {
            "interface": "cartesian_displacement",
            "robot_id": action.actor_id,
            "tracked_object_id": action.target_ids[0],
            "displacement_mm": [component * 1000.0 for component in displacement_si],
            "duration_ms": duration_si * 1000.0,
            "source_action_id": action.action_id,
            "canonical_semantics": {
                "displacement_m": list(displacement_si),
                "duration_s": duration_si,
                "frame": "world",
                "verb": action.verb,
            },
        }


class StructuredVirtualAdapter(StructuredAdapter):
    adapter_id = "structured-virtual-v1"
    adapter_kind = "virtual"

    def from_external(self, payload: Mapping[str, Any]) -> AdaptedTaskContext:
        root = _mapping(payload, "payload")
        snapshot = _mapping(root.get("simulation_snapshot"), "simulation_snapshot")
        rules = _mapping(root.get("rules"), "rules")
        task = _mapping(root.get("task"), "task")
        tick = _number(snapshot.get("tick"), "simulation_snapshot.tick", nonnegative=True)
        step_s = _number(
            snapshot.get("step_seconds"), "simulation_snapshot.step_seconds", nonnegative=True
        )
        if step_s <= 0.0:
            raise AdapterMappingError("simulation_snapshot.step_seconds must be positive")
        return self._context(
            source=_text(snapshot.get("source"), "simulation_snapshot.source"),
            environment=_text(root.get("environment_id"), "environment_id"),
            timestamp_s=tick * step_s,
            confidence=_probability(
                snapshot.get("confidence"), "simulation_snapshot.confidence"
            ),
            actor_id=_text(snapshot.get("actor_id"), "simulation_snapshot.actor_id"),
            object_id=_text(snapshot.get("object_id"), "simulation_snapshot.object_id"),
            position_m=_vector(
                snapshot.get("object_position_m"), "simulation_snapshot.object_position_m"
            ),
            position_uncertainty_m=_number(
                snapshot.get("position_uncertainty_m"),
                "simulation_snapshot.position_uncertainty_m",
                nonnegative=True,
            ),
            forbidden_minimum_m=_vector(
                rules.get("forbidden_minimum_m"), "rules.forbidden_minimum_m"
            ),
            forbidden_maximum_m=_vector(
                rules.get("forbidden_maximum_m"), "rules.forbidden_maximum_m"
            ),
            target_m=_vector(task.get("target_m"), "task.target_m"),
            tolerance_m=_number(task.get("tolerance_m"), "task.tolerance_m", nonnegative=True),
            source_metadata={
                "source_units": {"length": "m", "time": "simulation_step"},
                "tick": tick,
                "step_seconds": step_s,
                "environment_id": root.get("environment_id"),
            },
        )

    def to_external_action(self, action: Action) -> dict[str, Any]:
        displacement_si, duration_si = self._canonical_action(action)
        return {
            "command": "apply_displacement",
            "actor_id": action.actor_id,
            "object_id": action.target_ids[0],
            "delta_m": list(displacement_si),
            "duration_seconds": duration_si,
            "source_action_id": action.action_id,
            "canonical_semantics": {
                "displacement_m": list(displacement_si),
                "duration_s": duration_si,
                "frame": "world",
                "verb": action.verb,
            },
        }


def canonical_task_signature(context: AdaptedTaskContext) -> dict[str, Any]:
    """Return environment-neutral semantics for equivalence evaluation."""

    target_id = context.task.goal["target_entity_id"]
    entity = next(item for item in context.state.entities if item.entity_id == target_id)
    position = entity.properties["position"]
    goal = context.task.goal["position"]
    tolerance = context.task.goal["tolerance"]
    constraint = context.state.constraints[0]
    minimum = constraint.parameters["minimum"]
    maximum = constraint.parameters["maximum"]
    assert all(
        isinstance(value, Quantity)
        for value in (position, goal, tolerance, minimum, maximum)
    )
    return {
        "entity_types": sorted(entity.entity_type for entity in context.state.entities),
        "actor_capabilities": sorted(
            capability
            for actor in context.state.entities
            if actor.entity_id in context.state.actor_ids
            for capability in actor.capabilities
        ),
        "position_m": list(position.si_value()),
        "position_uncertainty_m": position.si_uncertainty(),
        "goal_m": list(goal.si_value()),
        "tolerance_m": tolerance.si_value(),
        "constraint_type": constraint.parameters["constraint_type"],
        "forbidden_minimum_m": list(minimum.si_value()),
        "forbidden_maximum_m": list(maximum.si_value()),
        "success_criteria": list(context.task.success_criteria),
        "safety_criteria": list(context.task.safety_criteria),
    }
