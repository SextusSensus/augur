"""Canonical, environment-neutral WorldModel contracts.

This module represents information; it intentionally contains no dynamics,
planning, control, perception, or task-specific model behavior.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from enum import Enum
from math import isfinite
from typing import Any, ClassVar, Mapping, TypeVar, get_origin, get_type_hints


JsonValue = None | bool | int | float | str | list["JsonValue"] | dict[str, "JsonValue"]
T = TypeVar("T", bound="Contract")


class ContractValidationError(ValueError):
    """Raised when a contract would accept ambiguous or malformed data."""


class TaskStatus(str, Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    BLOCKED = "blocked"
    UNSAFE = "unsafe"
    FAILED = "failed"
    UNCERTAIN = "uncertain"


class UncertaintyKind(str, Enum):
    ALEATORIC = "aleatoric"
    EPISTEMIC = "epistemic"
    MISSING = "missing"
    CONFLICTING = "conflicting"
    INFERRED = "inferred"


class ConstraintKind(str, Enum):
    PHYSICAL = "physical"
    SAFETY = "safety"
    PERMISSION = "permission"
    DEPENDENCY = "dependency"
    RESOURCE = "resource"
    CAPABILITY = "capability"


def _require_text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ContractValidationError(f"{name} must be a non-empty string")


def _require_mapping(value: Mapping[str, Any], name: str) -> None:
    if not isinstance(value, Mapping):
        raise ContractValidationError(f"{name} must be a mapping")
    for key in value:
        if not isinstance(key, str) or not key:
            raise ContractValidationError(f"{name} keys must be non-empty strings")


def _require_probability(value: float, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ContractValidationError(f"{name} must be numeric")
    if not isfinite(float(value)) or not 0.0 <= float(value) <= 1.0:
        raise ContractValidationError(f"{name} must be finite and in [0, 1]")


def _require_nonnegative(value: float, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ContractValidationError(f"{name} must be numeric")
    if not isfinite(float(value)) or float(value) < 0.0:
        raise ContractValidationError(f"{name} must be finite and non-negative")


def _jsonable(value: Any, path: str = "value") -> JsonValue:
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, float):
        if not isfinite(value):
            raise ContractValidationError(f"{path} contains a non-finite float")
        return value
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Contract):
        return value.to_dict()
    if isinstance(value, (list, tuple)):
        return [_jsonable(item, f"{path}[]") for item in value]
    if isinstance(value, Mapping):
        result: dict[str, JsonValue] = {}
        for key, item in value.items():
            if not isinstance(key, str) or not key:
                raise ContractValidationError(f"{path} contains an invalid mapping key")
            result[key] = _jsonable(item, f"{path}.{key}")
        return result
    raise ContractValidationError(f"{path} contains unsupported type {type(value).__name__}")


@dataclass(frozen=True, slots=True)
class Contract:
    """Base for versioned, typed and JSON-safe contracts."""

    schema_version: str = field(default="1.0", kw_only=True)
    _registry: ClassVar[dict[str, type["Contract"]]] = {}

    def __init_subclass__(cls, **kwargs: Any) -> None:
        # ``slots=True`` rebuilds dataclass types; avoiding zero-argument
        # ``super()`` here keeps registration valid for both class objects.
        Contract._registry[cls.__name__] = cls

    def __post_init__(self) -> None:
        _require_text(self.schema_version, "schema_version")

    def to_dict(self) -> dict[str, JsonValue]:
        payload: dict[str, JsonValue] = {"contract_type": type(self).__name__}
        for contract_field in fields(self):
            payload[contract_field.name] = _jsonable(
                getattr(self, contract_field.name), contract_field.name
            )
        return payload

    @classmethod
    def from_dict(cls: type[T], payload: Mapping[str, Any]) -> T:
        if not isinstance(payload, Mapping):
            raise ContractValidationError("serialized contract must be a mapping")
        contract_type = payload.get("contract_type")
        if contract_type != cls.__name__:
            raise ContractValidationError(
                f"expected contract_type {cls.__name__!r}, received {contract_type!r}"
            )
        allowed = {item.name for item in fields(cls)} | {"contract_type"}
        unknown = set(payload) - allowed
        if unknown:
            raise ContractValidationError(f"unknown serialized fields: {sorted(unknown)}")
        type_hints = get_type_hints(cls)
        kwargs = {
            item.name: _decode_value(payload[item.name], type_hints.get(item.name))
            for item in fields(cls)
            if item.name in payload
        }
        return cls(**kwargs)


def _decode_value(value: Any, expected_type: Any = None) -> Any:
    if isinstance(value, list):
        decoded = [_decode_value(item) for item in value]
        return tuple(decoded) if get_origin(expected_type) is tuple else decoded
    if isinstance(value, Mapping):
        contract_type = value.get("contract_type")
        if isinstance(contract_type, str) and contract_type in Contract._registry:
            return Contract._registry[contract_type].from_dict(value)
        return {str(key): _decode_value(item) for key, item in value.items()}
    return value


@dataclass(frozen=True, slots=True)
class Uncertainty(Contract):
    kind: UncertaintyKind | str
    target: str
    confidence: float
    description: str
    source: str

    def __post_init__(self) -> None:
        super(Uncertainty, self).__post_init__()
        object.__setattr__(self, "kind", UncertaintyKind(self.kind))
        _require_text(self.target, "target")
        _require_probability(self.confidence, "confidence")
        _require_text(self.description, "description")
        _require_text(self.source, "source")


@dataclass(frozen=True, slots=True)
class Entity(Contract):
    entity_id: str
    entity_type: str
    properties: Mapping[str, Any] = field(default_factory=dict)
    capabilities: tuple[str, ...] = ()
    constraints: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        super(Entity, self).__post_init__()
        _require_text(self.entity_id, "entity_id")
        _require_text(self.entity_type, "entity_type")
        _require_mapping(self.properties, "properties")
        _jsonable(self.properties, "properties")
        for value in (*self.capabilities, *self.constraints):
            _require_text(value, "capability or constraint reference")


@dataclass(frozen=True, slots=True)
class Relation(Contract):
    relation_type: str
    subject_id: str
    object_id: str
    properties: Mapping[str, Any] = field(default_factory=dict)
    confidence: float = 1.0

    def __post_init__(self) -> None:
        super(Relation, self).__post_init__()
        _require_text(self.relation_type, "relation_type")
        _require_text(self.subject_id, "subject_id")
        _require_text(self.object_id, "object_id")
        if self.subject_id == self.object_id:
            raise ContractValidationError("relation subject_id and object_id must differ")
        _require_mapping(self.properties, "properties")
        _jsonable(self.properties, "properties")
        _require_probability(self.confidence, "confidence")


@dataclass(frozen=True, slots=True)
class Constraint(Contract):
    constraint_id: str
    kind: ConstraintKind | str
    description: str
    parameters: Mapping[str, Any]
    hard: bool = True
    active: bool = True

    def __post_init__(self) -> None:
        super(Constraint, self).__post_init__()
        object.__setattr__(self, "kind", ConstraintKind(self.kind))
        _require_text(self.constraint_id, "constraint_id")
        _require_text(self.description, "description")
        _require_mapping(self.parameters, "parameters")
        _jsonable(self.parameters, "parameters")


@dataclass(frozen=True, slots=True)
class Observation(Contract):
    observation_id: str
    source: str
    timestamp: float
    entities: tuple[Entity, ...]
    quantities: Mapping[str, Any]
    confidence: float
    missing_fields: tuple[str, ...] = ()
    uncertainties: tuple[Uncertainty, ...] = ()
    adapter_metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        super(Observation, self).__post_init__()
        _require_text(self.observation_id, "observation_id")
        _require_text(self.source, "source")
        _require_nonnegative(self.timestamp, "timestamp")
        if not self.entities:
            raise ContractValidationError("entities must contain at least one entity")
        if any(not isinstance(item, Entity) for item in self.entities):
            raise ContractValidationError("entities must contain only Entity contracts")
        identifiers = [item.entity_id for item in self.entities]
        if len(identifiers) != len(set(identifiers)):
            raise ContractValidationError("observation entity identifiers must be unique")
        _require_mapping(self.quantities, "quantities")
        _jsonable(self.quantities, "quantities")
        _require_probability(self.confidence, "confidence")
        for name in self.missing_fields:
            _require_text(name, "missing field")
        if self.missing_fields and not self.uncertainties:
            raise ContractValidationError(
                "missing_fields requires at least one explicit uncertainty"
            )
        if self.missing_fields and self.confidence >= 1.0:
            raise ContractValidationError(
                "an incomplete observation cannot claim full confidence"
            )
        if any(not isinstance(item, Uncertainty) for item in self.uncertainties):
            raise ContractValidationError(
                "uncertainties must contain only Uncertainty contracts"
            )
        _require_mapping(self.adapter_metadata, "adapter_metadata")
        _jsonable(self.adapter_metadata, "adapter_metadata")


@dataclass(frozen=True, slots=True)
class State(Contract):
    state_id: str
    timestamp: float
    entities: tuple[Entity, ...]
    relations: tuple[Relation, ...]
    quantities: Mapping[str, Any]
    constraints: tuple[Constraint, ...]
    actor_ids: tuple[str, ...]
    uncertainties: tuple[Uncertainty, ...] = ()
    provenance: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        super(State, self).__post_init__()
        _require_text(self.state_id, "state_id")
        _require_nonnegative(self.timestamp, "timestamp")
        if not self.entities:
            raise ContractValidationError("state entities must not be empty")
        if any(not isinstance(item, Entity) for item in self.entities):
            raise ContractValidationError("state entities must contain Entity contracts")
        entity_ids = {item.entity_id for item in self.entities}
        if len(entity_ids) != len(self.entities):
            raise ContractValidationError("state entity identifiers must be unique")
        if any(not isinstance(item, Relation) for item in self.relations):
            raise ContractValidationError("relations must contain Relation contracts")
        for relation in self.relations:
            if relation.subject_id not in entity_ids or relation.object_id not in entity_ids:
                raise ContractValidationError("relation references an unknown entity")
        _require_mapping(self.quantities, "quantities")
        _jsonable(self.quantities, "quantities")
        if any(not isinstance(item, Constraint) for item in self.constraints):
            raise ContractValidationError("constraints must contain Constraint contracts")
        if not self.actor_ids:
            raise ContractValidationError("actor_ids must not be empty")
        if any(actor_id not in entity_ids for actor_id in self.actor_ids):
            raise ContractValidationError("actor_ids must reference state entities")
        if any(not isinstance(item, Uncertainty) for item in self.uncertainties):
            raise ContractValidationError(
                "uncertainties must contain Uncertainty contracts"
            )
        for source in self.provenance:
            _require_text(source, "provenance")


@dataclass(frozen=True, slots=True)
class Action(Contract):
    action_id: str
    actor_id: str
    verb: str
    target_ids: tuple[str, ...]
    parameters: Mapping[str, Any]
    preconditions: tuple[str, ...] = ()
    expected_cost: float | None = None
    expected_risk: float | None = None

    def __post_init__(self) -> None:
        super(Action, self).__post_init__()
        _require_text(self.action_id, "action_id")
        _require_text(self.actor_id, "actor_id")
        _require_text(self.verb, "verb")
        if not self.target_ids:
            raise ContractValidationError("target_ids must not be empty")
        for target_id in self.target_ids:
            _require_text(target_id, "target_id")
        _require_mapping(self.parameters, "parameters")
        if not self.parameters:
            raise ContractValidationError("action parameters must not be empty")
        _jsonable(self.parameters, "parameters")
        for condition in self.preconditions:
            _require_text(condition, "precondition")
        if self.expected_cost is not None:
            _require_nonnegative(self.expected_cost, "expected_cost")
        if self.expected_risk is not None:
            _require_probability(self.expected_risk, "expected_risk")


@dataclass(frozen=True, slots=True)
class Transition(Contract):
    transition_id: str
    prior_state: State
    action: Action
    predicted_next_state: State
    changed_entities: tuple[str, ...]
    changed_quantities: Mapping[str, Any]
    confidence: float
    uncertainty_changes: tuple[Uncertainty, ...] = ()
    violated_constraint_ids: tuple[str, ...] = ()
    explanation: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        super(Transition, self).__post_init__()
        _require_text(self.transition_id, "transition_id")
        if not isinstance(self.prior_state, State) or not isinstance(
            self.predicted_next_state, State
        ):
            raise ContractValidationError("transition states must be State contracts")
        if not isinstance(self.action, Action):
            raise ContractValidationError("transition action must be an Action contract")
        if self.predicted_next_state.timestamp < self.prior_state.timestamp:
            raise ContractValidationError("predicted state cannot precede prior state")
        prior_ids = {item.entity_id for item in self.prior_state.entities}
        for entity_id in self.changed_entities:
            if entity_id not in prior_ids:
                raise ContractValidationError("changed_entities references an unknown entity")
        _require_mapping(self.changed_quantities, "changed_quantities")
        _jsonable(self.changed_quantities, "changed_quantities")
        _require_probability(self.confidence, "confidence")
        if any(not isinstance(item, Uncertainty) for item in self.uncertainty_changes):
            raise ContractValidationError(
                "uncertainty_changes must contain Uncertainty contracts"
            )


@dataclass(frozen=True, slots=True)
class Task(Contract):
    task_id: str
    goal: Mapping[str, Any]
    success_criteria: tuple[str, ...]
    failure_criteria: tuple[str, ...]
    safety_criteria: tuple[str, ...]
    actor_ids: tuple[str, ...]
    resource_ids: tuple[str, ...]
    status: TaskStatus | str = TaskStatus.INCOMPLETE
    objective: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        super(Task, self).__post_init__()
        object.__setattr__(self, "status", TaskStatus(self.status))
        _require_text(self.task_id, "task_id")
        _require_mapping(self.goal, "goal")
        if not self.goal:
            raise ContractValidationError("goal must not be empty")
        _jsonable(self.goal, "goal")
        if not self.success_criteria:
            raise ContractValidationError("success_criteria must not be empty")
        for criterion in (
            *self.success_criteria,
            *self.failure_criteria,
            *self.safety_criteria,
        ):
            _require_text(criterion, "task criterion")
        if not self.actor_ids:
            raise ContractValidationError("task actor_ids must not be empty")
        _require_mapping(self.objective, "objective")
        _jsonable(self.objective, "objective")


@dataclass(frozen=True, slots=True)
class Prediction(Contract):
    prediction_id: str
    predicted_state: State
    confidence: float
    uncertainties: tuple[Uncertainty, ...]
    expected_benefits: Mapping[str, Any]
    expected_risks: Mapping[str, Any]
    violated_constraint_ids: tuple[str, ...]
    cost_estimate: float | None
    explanation: tuple[str, ...]

    def __post_init__(self) -> None:
        super(Prediction, self).__post_init__()
        _require_text(self.prediction_id, "prediction_id")
        if not isinstance(self.predicted_state, State):
            raise ContractValidationError("predicted_state must be a State contract")
        _require_probability(self.confidence, "confidence")
        if any(not isinstance(item, Uncertainty) for item in self.uncertainties):
            raise ContractValidationError(
                "uncertainties must contain Uncertainty contracts"
            )
        _require_mapping(self.expected_benefits, "expected_benefits")
        _require_mapping(self.expected_risks, "expected_risks")
        _jsonable(self.expected_benefits, "expected_benefits")
        _jsonable(self.expected_risks, "expected_risks")
        if self.cost_estimate is not None:
            _require_nonnegative(self.cost_estimate, "cost_estimate")


@dataclass(frozen=True, slots=True)
class Outcome(Contract):
    outcome_id: str
    resulting_state: State
    task_status: TaskStatus | str
    prediction_error: Mapping[str, Any]
    safety_status: TaskStatus | str
    uncertainties: tuple[Uncertainty, ...]
    lessons: tuple[str, ...]

    def __post_init__(self) -> None:
        super(Outcome, self).__post_init__()
        object.__setattr__(self, "task_status", TaskStatus(self.task_status))
        object.__setattr__(self, "safety_status", TaskStatus(self.safety_status))
        _require_text(self.outcome_id, "outcome_id")
        if not isinstance(self.resulting_state, State):
            raise ContractValidationError("resulting_state must be a State contract")
        _require_mapping(self.prediction_error, "prediction_error")
        _jsonable(self.prediction_error, "prediction_error")
        if any(not isinstance(item, Uncertainty) for item in self.uncertainties):
            raise ContractValidationError(
                "uncertainties must contain Uncertainty contracts"
            )


@dataclass(frozen=True, slots=True)
class Adapter(Contract):
    """Descriptor for an adapter boundary, not an adapter implementation."""

    adapter_id: str
    adapter_kind: str
    adapter_version: str
    input_contracts: tuple[str, ...]
    output_contracts: tuple[str, ...]
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        super(Adapter, self).__post_init__()
        _require_text(self.adapter_id, "adapter_id")
        _require_text(self.adapter_kind, "adapter_kind")
        _require_text(self.adapter_version, "adapter_version")
        if not self.input_contracts or not self.output_contracts:
            raise ContractValidationError(
                "adapter input_contracts and output_contracts must not be empty"
            )
        for contract_name in (*self.input_contracts, *self.output_contracts):
            _require_text(contract_name, "contract name")
        _require_mapping(self.metadata, "metadata")
        _jsonable(self.metadata, "metadata")


CORE_CONTRACT_TYPES: tuple[type[Contract], ...] = (
    Observation,
    State,
    Entity,
    Relation,
    Action,
    Transition,
    Constraint,
    Task,
    Prediction,
    Uncertainty,
    Outcome,
    Adapter,
)
