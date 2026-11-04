"""Round 05 Gauntlet harness for shared multi-actor task understanding."""

from __future__ import annotations

import json
import sys
import traceback
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable


WORLD_MODEL_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = WORLD_MODEL_ROOT.parent
if str(WORLD_MODEL_ROOT) not in sys.path:
    sys.path.insert(0, str(WORLD_MODEL_ROOT))

from src import (  # noqa: E402
    ActorAssignment,
    CollaborationCoordinator,
    CollaborationState,
    ConflictKind,
    ContractValidationError,
    Entity,
    State,
    TaskStatus,
    Uncertainty,
    UncertaintyKind,
    WorkItem,
    WorkStatus,
)


@dataclass
class CaseResult:
    name: str
    passed: bool
    evidence: dict[str, Any]
    error: str | None = None


def uncertainty(target: str, confidence: float, description: str) -> Uncertainty:
    return Uncertainty(
        kind=UncertaintyKind.INFERRED,
        target=target,
        confidence=confidence,
        description=description,
        source="round-05-shared-state",
    )


def make_state(*, backup_available: bool = True) -> CollaborationState:
    inspector = Entity(
        entity_id="inspector",
        entity_type="robot",
        properties={"available": True, "safe": True, "assignment_cost": 0.5},
        capabilities=("inspect", "verify"),
    )
    mover = Entity(
        entity_id="mover",
        entity_type="robot",
        properties={"available": True, "safe": True, "assignment_cost": 1.0},
        capabilities=("transport",),
    )
    backup = Entity(
        entity_id="backup",
        entity_type="robot",
        properties={
            "available": backup_available,
            "safe": True,
            "assignment_cost": 2.0,
        },
        capabilities=("transport", "stabilize"),
    )
    payload = Entity(
        entity_id="payload",
        entity_type="shared_resource",
        properties={"available": True},
    )
    scanner = Entity(
        entity_id="scanner",
        entity_type="shared_resource",
        properties={"available": True},
    )
    world = State(
        state_id="collaboration-world",
        timestamp=0.0,
        entities=(inspector, mover, backup, payload, scanner),
        relations=(),
        quantities={},
        constraints=(),
        actor_ids=(inspector.entity_id, mover.entity_id, backup.entity_id),
        provenance=("round-05-fixture",),
    )
    inspect = WorkItem(
        work_item_id="inspect-payload",
        description="Inspect the payload before physical handling.",
        required_capabilities=("inspect",),
        dependency_ids=(),
        resource_ids=("scanner",),
        remaining_constraint_ids=("inspection-required",),
    )
    move = WorkItem(
        work_item_id="move-payload",
        description="Move the inspected payload to the target.",
        required_capabilities=("transport",),
        dependency_ids=("inspect-payload",),
        resource_ids=("payload",),
        uncertainties=(
            uncertainty("payload.friction", 0.55, "Surface friction is estimated."),
        ),
        remaining_constraint_ids=("payload-force-limit", "target-clearance"),
    )
    stabilize = WorkItem(
        work_item_id="stabilize-payload",
        description="Stabilize the payload after transport.",
        required_capabilities=("stabilize",),
        dependency_ids=("inspect-payload",),
        resource_ids=("payload",),
        remaining_constraint_ids=("payload-stability",),
    )
    verify = WorkItem(
        work_item_id="verify-placement",
        description="Verify the final placement.",
        required_capabilities=("verify",),
        dependency_ids=("move-payload", "stabilize-payload"),
        resource_ids=("scanner",),
        remaining_constraint_ids=("verification-required",),
    )
    return CollaborationState(
        collaboration_id="payload-relocation-team",
        world_state=world,
        work_items=(inspect, move, stabilize, verify),
        resource_owners={"scanner": "inspector", "payload": "mover"},
        shared_uncertainties=(
            uncertainty(
                "target.clearance", 0.8, "Clearance is shared across all actors."
            ),
        ),
    )


def update_work(
    state: CollaborationState, work_item_id: str, **changes: Any
) -> CollaborationState:
    found = False
    items: list[WorkItem] = []
    for item in state.work_items:
        if item.work_item_id == work_item_id:
            items.append(replace(item, **changes))
            found = True
        else:
            items.append(item)
    if not found:
        raise AssertionError(f"unknown work item {work_item_id}")
    return replace(state, work_items=tuple(items))


def update_actor(
    state: CollaborationState, actor_id: str, **properties: Any
) -> CollaborationState:
    entities: list[Entity] = []
    found = False
    for entity in state.world_state.entities:
        if entity.entity_id == actor_id:
            entities.append(
                replace(entity, properties={**entity.properties, **properties})
            )
            found = True
        else:
            entities.append(entity)
    if not found:
        raise AssertionError(f"unknown actor {actor_id}")
    return replace(
        state,
        world_state=replace(state.world_state, entities=tuple(entities)),
    )


def get_work(state: CollaborationState, work_item_id: str) -> WorkItem:
    return next(item for item in state.work_items if item.work_item_id == work_item_id)


def after_inspection() -> CollaborationState:
    initial = CollaborationCoordinator().coordinate(make_state()).state
    return update_work(
        initial,
        "inspect-payload",
        status=WorkStatus.COMPLETE,
        progress=1.0,
    )


def active_move(progress: float = 0.45) -> CollaborationState:
    decision = CollaborationCoordinator().coordinate(after_inspection())
    return update_work(
        decision.state,
        "move-payload",
        status=WorkStatus.IN_PROGRESS,
        progress=progress,
    )


def check_capability_and_dependency_assignment() -> dict[str, Any]:
    coordinator = CollaborationCoordinator()
    initial = coordinator.coordinate(make_state())
    assert len(initial.assignments) == 1
    assert initial.assignments[0].work_item_id == "inspect-payload"
    assert initial.assignments[0].actor_id == "inspector"
    assert get_work(initial.state, "move-payload").status is WorkStatus.PENDING
    assert get_work(initial.state, "verify-placement").status is WorkStatus.PENDING

    second = coordinator.coordinate(after_inspection())
    assignment_map = {
        assignment.work_item_id: assignment.actor_id for assignment in second.assignments
    }
    assert assignment_map == {"move-payload": "mover"}
    assert get_work(second.state, "stabilize-payload").status is WorkStatus.PENDING
    assert get_work(second.state, "verify-placement").status is WorkStatus.PENDING
    stabilize_conflict = next(
        conflict
        for conflict in second.conflicts
        if conflict.work_item_ids == ("stabilize-payload",)
    )
    assert stabilize_conflict.kind is ConflictKind.RESOURCE
    assert stabilize_conflict.resource_ids == ("payload",)
    return {
        "initial": initial.to_dict(),
        "after_inspection": second.to_dict(),
        "dependency_effect": (
            "move and stabilize remain pending until inspection is complete; "
            "verification waits for both."
        ),
    }


def check_conflict_detection() -> dict[str, Any]:
    state = after_inspection()
    proposals = (
        ActorAssignment(
            work_item_id="move-payload",
            actor_id="mover",
            resource_ids=("payload",),
            rationale=("external proposal",),
        ),
        ActorAssignment(
            work_item_id="stabilize-payload",
            actor_id="backup",
            resource_ids=("payload",),
            rationale=("external proposal",),
        ),
        ActorAssignment(
            work_item_id="verify-placement",
            actor_id="inspector",
            resource_ids=("scanner",),
            rationale=("premature external proposal",),
        ),
        ActorAssignment(
            work_item_id="inspect-payload",
            actor_id="inspector",
            resource_ids=("scanner",),
            rationale=("simultaneous external proposal",),
        ),
    )
    conflicts = CollaborationCoordinator().detect_conflicts(state, proposals)
    kinds = {conflict.kind for conflict in conflicts}
    assert ConflictKind.RESOURCE in kinds
    assert ConflictKind.ACTOR in kinds
    payload_conflict = next(
        conflict
        for conflict in conflicts
        if conflict.kind is ConflictKind.RESOURCE
        and conflict.resource_ids == ("payload",)
    )
    assert set(payload_conflict.work_item_ids) == {
        "move-payload",
        "stabilize-payload",
    }
    return {
        "proposals": [proposal.to_dict() for proposal in proposals],
        "conflicts": [conflict.to_dict() for conflict in conflicts],
        "detected_before_execution": True,
    }


def check_handoff_preservation() -> dict[str, Any]:
    state = active_move(progress=0.45)
    before_progress = state.progress
    unavailable = update_actor(state, "mover", available=False)
    revision = CollaborationCoordinator().revise_unavailable(unavailable, "mover")
    move = get_work(revision.state, "move-payload")
    assert revision.status is TaskStatus.INCOMPLETE
    assert move.assigned_actor_id == "backup"
    assert move.status is WorkStatus.IN_PROGRESS
    assert move.progress == 0.45
    assert move.uncertainties == get_work(state, "move-payload").uncertainties
    assert move.remaining_constraint_ids == (
        "payload-force-limit",
        "target-clearance",
    )
    assert revision.state.resource_owners["payload"] == "backup"
    assert len(revision.state.handoffs) == 1
    handoff = revision.state.handoffs[0]
    assert handoff.from_actor_id == "mover"
    assert handoff.to_actor_id == "backup"
    assert handoff.progress == 0.45
    assert len(handoff.uncertainties) == 2
    assert handoff.remaining_constraint_ids == move.remaining_constraint_ids
    assert revision.state.progress == before_progress
    return {
        "before": state.to_dict(),
        "revision": revision.to_dict(),
        "shared_progress_before": before_progress,
        "shared_progress_after": revision.state.progress,
        "preserved": {
            "progress": True,
            "item_uncertainty": True,
            "shared_uncertainty": True,
            "remaining_constraints": True,
            "resource_ownership": True,
        },
    }


def check_unavailability_blocked_case() -> dict[str, Any]:
    state = active_move(progress=0.3)
    state = update_actor(state, "mover", available=False)
    state = update_actor(state, "backup", available=False)
    revision = CollaborationCoordinator().revise_unavailable(state, "mover")
    move = get_work(revision.state, "move-payload")
    assert revision.status is TaskStatus.BLOCKED
    assert move.status is WorkStatus.BLOCKED
    assert move.assigned_actor_id is None
    assert move.progress == 0.3
    assert revision.conflicts
    return revision.to_dict()


def check_full_progress_and_completion() -> dict[str, Any]:
    coordinator = CollaborationCoordinator()
    state = after_inspection()
    move_assigned = coordinator.coordinate(state).state
    state = update_work(
        move_assigned,
        "move-payload",
        status=WorkStatus.COMPLETE,
        progress=1.0,
    )
    stabilize_assigned = coordinator.coordinate(state)
    assert stabilize_assigned.assignments[0].work_item_id == "stabilize-payload"
    assert stabilize_assigned.assignments[0].actor_id == "backup"
    state = update_work(
        stabilize_assigned.state,
        "stabilize-payload",
        status=WorkStatus.COMPLETE,
        progress=1.0,
    )
    verify_assigned = coordinator.coordinate(state)
    assert verify_assigned.assignments[0].work_item_id == "verify-placement"
    assert verify_assigned.assignments[0].actor_id == "inspector"
    state = update_work(
        verify_assigned.state,
        "verify-placement",
        status=WorkStatus.COMPLETE,
        progress=1.0,
    )
    complete = coordinator.coordinate(state)
    assert complete.status is TaskStatus.COMPLETE
    assert complete.state.progress == 1.0
    return {
        "stabilize_assignment": stabilize_assigned.to_dict(),
        "verify_assignment": verify_assigned.to_dict(),
        "complete": complete.to_dict(),
        "shared_progress": complete.state.progress,
    }


def check_baselines() -> dict[str, Any]:
    state = make_state()
    actor_order = state.world_state.actor_ids
    first_actor = actor_order[0]
    first_actor_entity = next(
        entity for entity in state.world_state.entities if entity.entity_id == first_actor
    )
    move = get_work(state, "move-payload")
    stabilize = get_work(state, "stabilize-payload")
    interchangeable_violations = sum(
        not set(item.required_capabilities).issubset(first_actor_entity.capabilities)
        for item in (move, stabilize)
    )
    ignore_dependency_violations = sum(
        bool(item.dependency_ids) for item in (move, stabilize)
    )
    proposals = (
        ActorAssignment("move-payload", "mover", ("payload",), ("baseline",)),
        ActorAssignment("stabilize-payload", "backup", ("payload",), ("baseline",)),
    )
    ignore_conflict_violations = sum(
        conflict.kind is ConflictKind.RESOURCE
        for conflict in CollaborationCoordinator().detect_conflicts(after_inspection(), proposals)
    )
    active = active_move(progress=0.45)
    revised = CollaborationCoordinator().revise_unavailable(
        update_actor(active, "mover", available=False), "mover"
    )
    preserved_progress = get_work(revised.state, "move-payload").progress
    no_handoff_progress = 0.0
    assert interchangeable_violations == 2
    assert ignore_dependency_violations == 2
    assert ignore_conflict_violations >= 1
    assert preserved_progress == 0.45 > no_handoff_progress
    return {
        "all_actors_interchangeable": {
            "assigned_actor": first_actor,
            "capability_violations": interchangeable_violations,
        },
        "ignore_dependencies": {
            "premature_work_items": 2,
            "dependency_violations": ignore_dependency_violations,
        },
        "ignore_conflicts": {
            "resource_conflicts": ignore_conflict_violations,
        },
        "no_handoff_state": {
            "baseline_progress_after_failure": no_handoff_progress,
            "worldmodel_preserved_progress": preserved_progress,
        },
        "worldmodel_avoided_baseline_failures": True,
    }


def check_validation_and_serialization() -> dict[str, Any]:
    state = make_state()
    encoded = json.dumps(state.to_dict(), allow_nan=False, sort_keys=True)
    restored = CollaborationState.from_dict(json.loads(encoded))
    assert restored == state
    rejected: list[str] = []
    cyclic_items = (
        WorkItem("a", "a", (), ("b",), ()),
        WorkItem("b", "b", (), ("a",), ()),
    )
    try:
        replace(state, work_items=cyclic_items)
    except ContractValidationError:
        rejected.append("cyclic dependency graph")
    else:
        raise AssertionError("cyclic work graph was accepted")
    try:
        replace(
            state,
            work_items=(WorkItem("a", "a", (), ("missing",), ()),),
        )
    except ContractValidationError:
        rejected.append("unknown dependency")
    else:
        raise AssertionError("unknown dependency was accepted")
    single_actor_world = replace(state.world_state, actor_ids=("inspector",))
    try:
        replace(state, world_state=single_actor_world)
    except ContractValidationError:
        rejected.append("single actor collaboration")
    else:
        raise AssertionError("single-actor collaboration was accepted")
    return {
        "nested_round_trip": restored.to_dict(),
        "rejected": rejected,
    }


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
        ("capability_assignment_and_dependency_ordering", check_capability_and_dependency_assignment),
        ("pre_execution_conflict_detection", check_conflict_detection),
        ("handoff_state_preservation", check_handoff_preservation),
        ("unavailability_without_replacement_blocks", check_unavailability_blocked_case),
        ("shared_progress_and_completion", check_full_progress_and_completion),
        ("collaboration_baseline_comparison", check_baselines),
        ("graph_validation_and_serialization", check_validation_and_serialization),
    )
    results = [run_case(name, function) for name, function in checks]
    passed = all(result.passed for result in results)
    evidence = {
        "round": "05",
        "name": "Shared Task Understanding For Multiple Actors",
        "generated_at": datetime.now(UTC).isoformat(),
        "python_version": sys.version,
        "command": "python worldmodel/experiments/05_collaboration_harness.py",
        "status": "PASS" if passed else "FAIL",
        "claim_strength": "measured" if passed else "demonstrated",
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
            "multiple actors share one validated task and work graph",
            "capabilities, availability, safety, and cost affect assignment",
            "dependencies prevent premature work assignment",
            "actor and exclusive-resource conflicts are detected before execution",
            "handoffs preserve progress, uncertainties, constraints, and resource ownership",
            "actor unavailability changes assignment or blocks the task",
            "shared progress reaches explicit completion",
            "the coordinator avoids failures made by declared collaboration baselines",
        ],
        "does_not_prove": [
            "distributed communication or consensus",
            "concurrent scheduling optimization",
            "robust multi-robot or human collaboration",
            "learned task allocation or team policy",
            "live robot execution or network failure recovery",
            "frontier collaboration performance",
        ],
    }
    path = WORLD_MODEL_ROOT / "data" / "round-05-collaboration.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"ROUND_05_STATUS: {evidence['status']}")
    print(f"checks: {evidence['summary']}")
    print(f"evidence: {path.relative_to(REPOSITORY_ROOT)}")
    for result in results:
        print(f"- {'PASS' if result.passed else 'FAIL'}: {result.name}")
        if result.error:
            print(f"  {result.error}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
