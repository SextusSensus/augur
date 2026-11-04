"""Round 01 Gauntlet harness for canonical WorldModel contracts."""

from __future__ import annotations

import json
import sys
import traceback
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable


WORLD_MODEL_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = WORLD_MODEL_ROOT.parent
if str(WORLD_MODEL_ROOT) not in sys.path:
    sys.path.insert(0, str(WORLD_MODEL_ROOT))

from src.contracts import (  # noqa: E402
    CORE_CONTRACT_TYPES,
    Action,
    Adapter,
    Constraint,
    ConstraintKind,
    Contract,
    ContractValidationError,
    Entity,
    Observation,
    Outcome,
    Prediction,
    Relation,
    State,
    Task,
    TaskStatus,
    Transition,
    Uncertainty,
    UncertaintyKind,
)


@dataclass
class CaseResult:
    name: str
    passed: bool
    evidence: dict[str, Any]
    error: str | None = None


def physical_case() -> dict[str, Contract]:
    robot = Entity(
        entity_id="robot-arm-01",
        entity_type="robot",
        properties={
            "joint_position_rad": [0.0, 0.4, -0.2],
            "end_effector_position_m": [0.20, 0.10, 0.15],
        },
        capabilities=("push", "stop"),
        constraints=("force-limit",),
    )
    block = Entity(
        entity_id="block-01",
        entity_type="rigid_object",
        properties={
            "mass_kg": 0.25,
            "position_m": [0.30, 0.10, 0.0],
            "velocity_m_s": [0.0, 0.0, 0.0],
        },
    )
    table = Entity(
        entity_id="table-01",
        entity_type="surface",
        properties={"frame": "world", "height_m": 0.0},
    )
    support = Relation(
        relation_type="supported_by",
        subject_id=block.entity_id,
        object_id=table.entity_id,
        confidence=1.0,
    )
    force_limit = Constraint(
        constraint_id="force-limit",
        kind=ConstraintKind.SAFETY,
        description="End-effector contact force must remain within the test limit.",
        parameters={"maximum_force_n": 12.0},
    )
    observation = Observation(
        observation_id="physical-observation-001",
        source="structured-simulator-state",
        timestamp=0.0,
        entities=(robot, block, table),
        quantities={"control_frequency_hz": 20.0, "frame": "world"},
        confidence=0.98,
        adapter_metadata={"environment": "round-01-fixture"},
    )
    state = State(
        state_id="physical-state-000",
        timestamp=0.0,
        entities=(robot, block, table),
        relations=(support,),
        quantities={"control_frequency_hz": 20.0, "gravity_m_s2": 9.81},
        constraints=(force_limit,),
        actor_ids=(robot.entity_id,),
        provenance=(observation.observation_id,),
    )
    action = Action(
        action_id="physical-action-001",
        actor_id=robot.entity_id,
        verb="push",
        target_ids=(block.entity_id,),
        parameters={
            "direction_unit_vector": [1.0, 0.0, 0.0],
            "speed_m_s": 0.10,
            "duration_s": 0.50,
        },
        preconditions=("block reachable", "force limit active"),
        expected_cost=0.05,
        expected_risk=0.02,
    )
    next_block = Entity(
        entity_id=block.entity_id,
        entity_type=block.entity_type,
        properties={**block.properties, "position_m": [0.34, 0.10, 0.0]},
    )
    next_state = State(
        state_id="physical-state-001",
        timestamp=0.5,
        entities=(robot, next_block, table),
        relations=(support,),
        quantities=state.quantities,
        constraints=(force_limit,),
        actor_ids=(robot.entity_id,),
        provenance=(observation.observation_id,),
    )
    transition = Transition(
        transition_id="physical-transition-001",
        prior_state=state,
        action=action,
        predicted_next_state=next_state,
        changed_entities=(block.entity_id,),
        changed_quantities={"block-01.position_m": [0.04, 0.0, 0.0]},
        confidence=0.75,
        explanation=("fixture records an expected change; it does not compute physics",),
    )
    task = Task(
        task_id="push-block-to-target",
        goal={"block-01.position_m": [0.40, 0.10, 0.0], "tolerance_m": 0.01},
        success_criteria=("block is within target tolerance",),
        failure_criteria=("episode timeout",),
        safety_criteria=("force-limit is not violated",),
        actor_ids=(robot.entity_id,),
        resource_ids=(block.entity_id, table.entity_id),
        status=TaskStatus.INCOMPLETE,
        objective={"name": "final_position_error", "unit": "m", "minimize": True},
    )
    prediction = Prediction(
        prediction_id="physical-prediction-001",
        predicted_state=next_state,
        confidence=0.75,
        uncertainties=(),
        expected_benefits={"target_distance_reduction_m": 0.04},
        expected_risks={"force_limit_violation_probability": 0.02},
        violated_constraint_ids=(),
        cost_estimate=0.05,
        explanation=("fixture preserves a prediction record without producing it",),
    )
    outcome = Outcome(
        outcome_id="physical-outcome-001",
        resulting_state=next_state,
        task_status=TaskStatus.INCOMPLETE,
        prediction_error={"position_error_m": 0.0},
        safety_status=TaskStatus.COMPLETE,
        uncertainties=(),
        lessons=("contract fixture only",),
    )
    adapter = Adapter(
        adapter_id="structured-simulator-descriptor",
        adapter_kind="observation_boundary",
        adapter_version="0.1",
        input_contracts=("external structured state",),
        output_contracts=("Observation",),
        metadata={"implemented": False},
    )
    return {
        "entity": robot,
        "relation": support,
        "constraint": force_limit,
        "uncertainty": Uncertainty(
            kind=UncertaintyKind.INFERRED,
            target="block-01.friction",
            confidence=0.4,
            description="Friction is intentionally absent from the fixture state.",
            source="round-01-harness",
        ),
        "observation": observation,
        "state": state,
        "action": action,
        "transition": transition,
        "task": task,
        "prediction": prediction,
        "outcome": outcome,
        "adapter": adapter,
    }


def virtual_case() -> dict[str, Contract]:
    agent = Entity(
        entity_id="agent-01",
        entity_type="virtual_agent",
        properties={"workspace": "sandbox"},
        capabilities=("modify", "validate"),
    )
    artifact = Entity(
        entity_id="artifact-01",
        entity_type="virtual_artifact",
        properties={"revision": 4, "locked": False},
    )
    registry = Entity(
        entity_id="registry-01",
        entity_type="virtual_resource",
        properties={"available": True},
    )
    relation = Relation(
        relation_type="registered_in",
        subject_id=artifact.entity_id,
        object_id=registry.entity_id,
        confidence=1.0,
    )
    permission = Constraint(
        constraint_id="write-permission",
        kind=ConstraintKind.PERMISSION,
        description="Actor must have permission before modifying the artifact.",
        parameters={"allowed_actor_ids": [agent.entity_id]},
    )
    observation = Observation(
        observation_id="virtual-observation-001",
        source="structured-virtual-environment",
        timestamp=10.0,
        entities=(agent, artifact, registry),
        quantities={"remaining_operations": 8},
        confidence=1.0,
        adapter_metadata={"environment": "round-01-virtual-fixture"},
    )
    state = State(
        state_id="virtual-state-000",
        timestamp=10.0,
        entities=(agent, artifact, registry),
        relations=(relation,),
        quantities={"remaining_operations": 8},
        constraints=(permission,),
        actor_ids=(agent.entity_id,),
        provenance=(observation.observation_id,),
    )
    action = Action(
        action_id="virtual-action-001",
        actor_id=agent.entity_id,
        verb="modify",
        target_ids=(artifact.entity_id,),
        parameters={"field": "revision", "new_value": 5},
        preconditions=("write-permission active",),
        expected_cost=1.0,
        expected_risk=0.0,
    )
    next_artifact = Entity(
        entity_id=artifact.entity_id,
        entity_type=artifact.entity_type,
        properties={"revision": 5, "locked": False},
    )
    next_state = State(
        state_id="virtual-state-001",
        timestamp=11.0,
        entities=(agent, next_artifact, registry),
        relations=(relation,),
        quantities={"remaining_operations": 7},
        constraints=(permission,),
        actor_ids=(agent.entity_id,),
        provenance=(observation.observation_id,),
    )
    transition = Transition(
        transition_id="virtual-transition-001",
        prior_state=state,
        action=action,
        predicted_next_state=next_state,
        changed_entities=(artifact.entity_id,),
        changed_quantities={"artifact-01.revision": {"from": 4, "to": 5}},
        confidence=1.0,
        explanation=("fixture records a rule-governed change",),
    )
    task = Task(
        task_id="revise-artifact",
        goal={"artifact-01.revision": 5},
        success_criteria=("artifact revision equals 5",),
        failure_criteria=("operation budget exhausted",),
        safety_criteria=("write permission remains valid",),
        actor_ids=(agent.entity_id,),
        resource_ids=(artifact.entity_id, registry.entity_id),
        status=TaskStatus.INCOMPLETE,
        objective={"name": "operations_used", "minimize": True},
    )
    prediction = Prediction(
        prediction_id="virtual-prediction-001",
        predicted_state=next_state,
        confidence=1.0,
        uncertainties=(),
        expected_benefits={"goal_satisfied": True},
        expected_risks={"permission_violation": False},
        violated_constraint_ids=(),
        cost_estimate=1.0,
        explanation=("fixture preserves a prediction record without planning",),
    )
    outcome = Outcome(
        outcome_id="virtual-outcome-001",
        resulting_state=next_state,
        task_status=TaskStatus.COMPLETE,
        prediction_error={"revision_error": 0},
        safety_status=TaskStatus.COMPLETE,
        uncertainties=(),
        lessons=("contract fixture only",),
    )
    adapter = Adapter(
        adapter_id="virtual-environment-descriptor",
        adapter_kind="observation_boundary",
        adapter_version="0.1",
        input_contracts=("external virtual state",),
        output_contracts=("Observation",),
        metadata={"implemented": False},
    )
    return {
        "entity": agent,
        "relation": relation,
        "constraint": permission,
        "uncertainty": Uncertainty(
            kind=UncertaintyKind.EPISTEMIC,
            target="registry availability after operation",
            confidence=0.8,
            description="Future resource availability is not guaranteed.",
            source="round-01-harness",
        ),
        "observation": observation,
        "state": state,
        "action": action,
        "transition": transition,
        "task": task,
        "prediction": prediction,
        "outcome": outcome,
        "adapter": adapter,
    }


def check_required_contracts() -> dict[str, Any]:
    required = {
        "Observation",
        "State",
        "Entity",
        "Relation",
        "Action",
        "Transition",
        "Constraint",
        "Task",
        "Prediction",
        "Uncertainty",
        "Outcome",
        "Adapter",
    }
    actual = {contract_type.__name__ for contract_type in CORE_CONTRACT_TYPES}
    assert actual == required, f"contract mismatch: {sorted(required ^ actual)}"
    return {"required": sorted(required), "actual": sorted(actual)}


def check_shared_contract_family() -> dict[str, Any]:
    physical = physical_case()
    virtual = virtual_case()
    physical_types = {key: type(value).__name__ for key, value in physical.items()}
    virtual_types = {key: type(value).__name__ for key, value in virtual.items()}
    assert physical_types == virtual_types
    assert isinstance(physical["state"], State)
    assert isinstance(virtual["state"], State)
    return {"physical_types": physical_types, "virtual_types": virtual_types}


def check_invalid_observations() -> dict[str, Any]:
    rejected: list[str] = []
    invalid_builders: list[tuple[str, Callable[[], Observation]]] = [
        (
            "empty source",
            lambda: Observation(
                observation_id="invalid-1",
                source="",
                timestamp=0.0,
                entities=(Entity("e1", "object"),),
                quantities={},
                confidence=1.0,
            ),
        ),
        (
            "missing fields without uncertainty",
            lambda: Observation(
                observation_id="invalid-2",
                source="sensor",
                timestamp=0.0,
                entities=(Entity("e1", "object"),),
                quantities={},
                confidence=0.5,
                missing_fields=("position",),
            ),
        ),
        (
            "missing fields with full confidence",
            lambda: Observation(
                observation_id="invalid-3",
                source="sensor",
                timestamp=0.0,
                entities=(Entity("e1", "object"),),
                quantities={},
                confidence=1.0,
                missing_fields=("position",),
                uncertainties=(
                    Uncertainty(
                        kind=UncertaintyKind.MISSING,
                        target="position",
                        confidence=0.0,
                        description="position missing",
                        source="sensor",
                    ),
                ),
            ),
        ),
        (
            "malformed confidence",
            lambda: Observation(
                observation_id="invalid-4",
                source="sensor",
                timestamp=0.0,
                entities=(Entity("e1", "object"),),
                quantities={},
                confidence=1.4,
            ),
        ),
    ]
    for label, builder in invalid_builders:
        try:
            builder()
        except (ContractValidationError, TypeError, ValueError):
            rejected.append(label)
        else:
            raise AssertionError(f"invalid observation accepted: {label}")

    explicitly_uncertain = Observation(
        observation_id="uncertain-observation",
        source="partial-sensor",
        timestamp=1.0,
        entities=(Entity("object-1", "object"),),
        quantities={},
        confidence=0.4,
        missing_fields=("object-1.position",),
        uncertainties=(
            Uncertainty(
                kind=UncertaintyKind.MISSING,
                target="object-1.position",
                confidence=0.0,
                description="No position measurement was received.",
                source="partial-sensor",
            ),
        ),
    )
    assert explicitly_uncertain.missing_fields
    assert explicitly_uncertain.uncertainties
    assert explicitly_uncertain.confidence < 1.0
    return {
        "rejected_cases": rejected,
        "accepted_uncertain_case": explicitly_uncertain.to_dict(),
    }


def check_serialization() -> dict[str, Any]:
    fixtures = physical_case()
    round_trips: dict[str, bool] = {}
    for value in fixtures.values():
        payload = value.to_dict()
        encoded = json.dumps(payload, sort_keys=True, allow_nan=False)
        decoded_payload = json.loads(encoded)
        restored = type(value).from_dict(decoded_payload)
        round_trips[type(value).__name__] = restored == value
        assert restored == value, f"round trip changed {type(value).__name__}"
        assert restored.to_dict() == payload
    expected = {contract_type.__name__ for contract_type in CORE_CONTRACT_TYPES}
    assert set(round_trips) == expected
    return {"round_trips": round_trips}


def check_action_conditioning_record() -> dict[str, Any]:
    fixture = physical_case()
    transition_a = fixture["transition"]
    assert isinstance(transition_a, Transition)
    faster_action = Action(
        action_id="physical-action-002",
        actor_id=transition_a.action.actor_id,
        verb=transition_a.action.verb,
        target_ids=transition_a.action.target_ids,
        parameters={
            **transition_a.action.parameters,
            "speed_m_s": 0.20,
        },
        preconditions=transition_a.action.preconditions,
        expected_cost=0.10,
        expected_risk=0.04,
    )
    transition_b = Transition(
        transition_id="physical-transition-002",
        prior_state=transition_a.prior_state,
        action=faster_action,
        predicted_next_state=transition_a.predicted_next_state,
        changed_entities=transition_a.changed_entities,
        changed_quantities=transition_a.changed_quantities,
        confidence=transition_a.confidence,
        explanation=("distinct action parameters are preserved",),
    )
    assert transition_a.action.parameters != transition_b.action.parameters
    assert transition_a.to_dict() != transition_b.to_dict()
    assert transition_a.to_dict()["action"] != transition_b.to_dict()["action"]
    return {
        "action_a_parameters": transition_a.action.to_dict()["parameters"],
        "action_b_parameters": transition_b.action.to_dict()["parameters"],
        "distinct_transition_records": True,
        "limitation": "No dynamics are computed in Round 01.",
    }


def check_status_values() -> dict[str, Any]:
    required = {
        "complete",
        "incomplete",
        "blocked",
        "unsafe",
        "failed",
        "uncertain",
    }
    actual = {status.value for status in TaskStatus}
    assert actual == required
    task_statuses = {
        Task(
            task_id=f"status-{status.value}",
            goal={"expected_status": status.value},
            success_criteria=("status represented",),
            failure_criteria=(),
            safety_criteria=(),
            actor_ids=("actor",),
            resource_ids=(),
            status=status,
        ).status.value
        for status in TaskStatus
    }
    outcome_statuses = {
        Outcome(
            outcome_id=f"outcome-{status.value}",
            resulting_state=physical_case()["state"],
            task_status=status,
            prediction_error={},
            safety_status=status,
            uncertainties=(),
            lessons=(),
        ).task_status.value
        for status in TaskStatus
    }
    assert task_statuses == required
    assert outcome_statuses == required
    return {"required": sorted(required), "task": sorted(task_statuses), "outcome": sorted(outcome_statuses)}


def check_scope_boundary() -> dict[str, Any]:
    source = (WORLD_MODEL_ROOT / "src" / "contracts.py").read_text(encoding="utf-8")
    forbidden_definitions = (
        "class Planner",
        "class Controller",
        "class PhysicsEngine",
        "class LearnedModel",
        "def plan(",
        "def predict_dynamics(",
        "def train(",
    )
    found = [token for token in forbidden_definitions if token in source]
    assert not found, f"out-of-scope model logic found: {found}"
    return {
        "forbidden_definitions_found": found,
        "note": "This lexical guard supplements human scope review; it does not prove future behavioral correctness.",
    }


def run_case(name: str, function: Callable[[], dict[str, Any]]) -> CaseResult:
    try:
        return CaseResult(name=name, passed=True, evidence=function())
    except Exception as error:  # harness must preserve critic evidence
        return CaseResult(
            name=name,
            passed=False,
            evidence={},
            error="".join(traceback.format_exception_only(type(error), error)).strip(),
        )


def main() -> int:
    checks: tuple[tuple[str, Callable[[], dict[str, Any]]], ...] = (
        ("required_contracts", check_required_contracts),
        ("shared_physical_virtual_contract_family", check_shared_contract_family),
        ("invalid_observation_handling", check_invalid_observations),
        ("serialization_round_trip", check_serialization),
        ("action_conditioning_record", check_action_conditioning_record),
        ("task_and_outcome_status_values", check_status_values),
        ("round_01_scope_boundary", check_scope_boundary),
    )
    results = [run_case(name, check) for name, check in checks]
    passed = all(result.passed for result in results)
    evidence = {
        "round": "01",
        "name": "Contracted World State",
        "generated_at": datetime.now(UTC).isoformat(),
        "python_version": sys.version,
        "command": "python worldmodel/experiments/01_contracts_harness.py",
        "status": "PASS" if passed else "FAIL",
        "claim_strength": "represented" if passed else "described",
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
            "required contracts exist and validate required structure",
            "physical and virtual fixtures use the same contract family",
            "malformed or unjustifiably trusted observations are rejected",
            "explicitly uncertain incomplete observations are representable",
            "all core contracts round-trip through JSON",
            "different action parameters remain distinguishable in transition records",
            "required task and outcome status values are representable",
        ],
        "does_not_prove": [
            "physical dynamics",
            "learned world modeling",
            "planning or optimization",
            "robot or simulator adapter behavior",
            "physical/virtual transfer behavior",
            "collaboration intelligence",
            "frontier comparability",
        ],
    }
    evidence_path = WORLD_MODEL_ROOT / "data" / "round-01-contracts.json"
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(
        json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"ROUND_01_STATUS: {evidence['status']}")
    print(f"checks: {evidence['summary']}")
    print(f"evidence: {evidence_path.relative_to(REPOSITORY_ROOT)}")
    for result in results:
        print(f"- {'PASS' if result.passed else 'FAIL'}: {result.name}")
        if result.error:
            print(f"  {result.error}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

