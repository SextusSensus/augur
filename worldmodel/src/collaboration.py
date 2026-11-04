"""Shared multi-actor task coordination for Round 05.

The coordinator operates on an explicit dependency graph and shared state. It
does not communicate with robots, generate low-level actions, or learn a team
policy.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from math import isfinite
from typing import Any, Mapping, Sequence

from .contracts import (
    Contract,
    ContractValidationError,
    Entity,
    State,
    TaskStatus,
    Uncertainty,
)


class WorkStatus(str, Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETE = "complete"
    BLOCKED = "blocked"
    UNSAFE = "unsafe"
    FAILED = "failed"


class ConflictKind(str, Enum):
    RESOURCE = "resource"
    ACTOR = "actor"
    CAPABILITY = "capability"
    AVAILABILITY = "availability"
    SAFETY = "safety"


@dataclass(frozen=True, slots=True)
class WorkItem(Contract):
    work_item_id: str
    description: str
    required_capabilities: tuple[str, ...]
    dependency_ids: tuple[str, ...]
    resource_ids: tuple[str, ...]
    status: WorkStatus | str = WorkStatus.PENDING
    assigned_actor_id: str | None = None
    progress: float = 0.0
    uncertainties: tuple[Uncertainty, ...] = ()
    remaining_constraint_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        super(WorkItem, self).__post_init__()
        object.__setattr__(self, "status", WorkStatus(self.status))
        if not self.work_item_id.strip():
            raise ContractValidationError("work_item_id must be non-empty")
        if not self.description.strip():
            raise ContractValidationError("work item description must be non-empty")
        for label, values in (
            ("required capability", self.required_capabilities),
            ("dependency", self.dependency_ids),
            ("resource", self.resource_ids),
            ("remaining constraint", self.remaining_constraint_ids),
        ):
            if any(not isinstance(value, str) or not value.strip() for value in values):
                raise ContractValidationError(f"{label} identifiers must be non-empty")
            if len(values) != len(set(values)):
                raise ContractValidationError(f"{label} identifiers must be unique")
        if self.work_item_id in self.dependency_ids:
            raise ContractValidationError("work item cannot depend on itself")
        if not isfinite(self.progress) or not 0.0 <= self.progress <= 1.0:
            raise ContractValidationError("work item progress must be finite and in [0, 1]")
        if self.status is WorkStatus.COMPLETE and self.progress != 1.0:
            raise ContractValidationError("complete work must have progress 1.0")
        if self.status in {WorkStatus.ASSIGNED, WorkStatus.IN_PROGRESS}:
            if self.assigned_actor_id is None:
                raise ContractValidationError("assigned or active work requires an actor")
        if self.assigned_actor_id is not None and not self.assigned_actor_id.strip():
            raise ContractValidationError("assigned_actor_id must be non-empty")
        if any(not isinstance(item, Uncertainty) for item in self.uncertainties):
            raise ContractValidationError("work uncertainties must be Uncertainty contracts")


@dataclass(frozen=True, slots=True)
class ActorAssignment(Contract):
    work_item_id: str
    actor_id: str
    resource_ids: tuple[str, ...]
    rationale: tuple[str, ...]

    def __post_init__(self) -> None:
        super(ActorAssignment, self).__post_init__()
        if not self.work_item_id.strip() or not self.actor_id.strip():
            raise ContractValidationError("assignment identifiers must be non-empty")
        if any(not value.strip() for value in self.resource_ids):
            raise ContractValidationError("assignment resource identifiers must be non-empty")
        if not self.rationale or any(not value.strip() for value in self.rationale):
            raise ContractValidationError("assignment rationale must be explicit")


@dataclass(frozen=True, slots=True)
class CollaborationConflict(Contract):
    conflict_id: str
    kind: ConflictKind | str
    work_item_ids: tuple[str, ...]
    actor_ids: tuple[str, ...]
    resource_ids: tuple[str, ...]
    reason: str

    def __post_init__(self) -> None:
        super(CollaborationConflict, self).__post_init__()
        object.__setattr__(self, "kind", ConflictKind(self.kind))
        if not self.conflict_id.strip() or not self.reason.strip():
            raise ContractValidationError("conflict id and reason must be non-empty")
        if not self.work_item_ids:
            raise ContractValidationError("conflict must reference work")


@dataclass(frozen=True, slots=True)
class Handoff(Contract):
    handoff_id: str
    work_item_id: str
    from_actor_id: str
    to_actor_id: str
    progress: float
    uncertainties: tuple[Uncertainty, ...]
    remaining_constraint_ids: tuple[str, ...]
    resource_ids: tuple[str, ...]
    reason: str

    def __post_init__(self) -> None:
        super(Handoff, self).__post_init__()
        for name in (
            "handoff_id",
            "work_item_id",
            "from_actor_id",
            "to_actor_id",
            "reason",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ContractValidationError(f"{name} must be non-empty")
        if self.from_actor_id == self.to_actor_id:
            raise ContractValidationError("handoff actors must differ")
        if not isfinite(self.progress) or not 0.0 <= self.progress <= 1.0:
            raise ContractValidationError("handoff progress must be finite and in [0, 1]")
        if any(not isinstance(item, Uncertainty) for item in self.uncertainties):
            raise ContractValidationError("handoff uncertainties must be contracts")


@dataclass(frozen=True, slots=True)
class CollaborationState(Contract):
    collaboration_id: str
    world_state: State
    work_items: tuple[WorkItem, ...]
    resource_owners: Mapping[str, str]
    handoffs: tuple[Handoff, ...] = ()
    shared_uncertainties: tuple[Uncertainty, ...] = ()

    def __post_init__(self) -> None:
        super(CollaborationState, self).__post_init__()
        if not self.collaboration_id.strip():
            raise ContractValidationError("collaboration_id must be non-empty")
        if not isinstance(self.world_state, State):
            raise ContractValidationError("world_state must be a State contract")
        if len(self.world_state.actor_ids) < 2:
            raise ContractValidationError("collaboration requires at least two actors")
        if not self.work_items:
            raise ContractValidationError("collaboration requires work items")
        if any(not isinstance(item, WorkItem) for item in self.work_items):
            raise ContractValidationError("work_items must contain WorkItem contracts")
        work_ids = [item.work_item_id for item in self.work_items]
        if len(work_ids) != len(set(work_ids)):
            raise ContractValidationError("work item identifiers must be unique")
        known_work = set(work_ids)
        for item in self.work_items:
            unknown = set(item.dependency_ids) - known_work
            if unknown:
                raise ContractValidationError(
                    f"work item {item.work_item_id} has unknown dependencies {sorted(unknown)}"
                )
            if item.assigned_actor_id is not None and item.assigned_actor_id not in self.world_state.actor_ids:
                raise ContractValidationError("work assignment references an unknown actor")
        self._validate_acyclic()
        if not isinstance(self.resource_owners, Mapping):
            raise ContractValidationError("resource_owners must be a mapping")
        for resource_id, actor_id in self.resource_owners.items():
            if not resource_id or actor_id not in self.world_state.actor_ids:
                raise ContractValidationError("resource owner must reference a known actor")
        if any(not isinstance(item, Handoff) for item in self.handoffs):
            raise ContractValidationError("handoffs must contain Handoff contracts")
        if any(not isinstance(item, Uncertainty) for item in self.shared_uncertainties):
            raise ContractValidationError("shared uncertainties must be contracts")

    def _validate_acyclic(self) -> None:
        graph = {item.work_item_id: item.dependency_ids for item in self.work_items}
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(node: str) -> None:
            if node in visiting:
                raise ContractValidationError("work dependency graph contains a cycle")
            if node in visited:
                return
            visiting.add(node)
            for dependency in graph[node]:
                visit(dependency)
            visiting.remove(node)
            visited.add(node)

        for node in graph:
            visit(node)

    @property
    def progress(self) -> float:
        """Mean normalized progress across the shared work graph."""

        return sum(item.progress for item in self.work_items) / len(self.work_items)


@dataclass(frozen=True, slots=True)
class CollaborationDecision:
    state: CollaborationState
    assignments: tuple[ActorAssignment, ...]
    conflicts: tuple[CollaborationConflict, ...]
    status: TaskStatus
    trace: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "state": self.state.to_dict(),
            "assignments": [item.to_dict() for item in self.assignments],
            "conflicts": [item.to_dict() for item in self.conflicts],
            "status": self.status.value,
            "trace": list(self.trace),
        }


class CollaborationCoordinator:
    """Assign ready work and revise active work from one shared state."""

    def coordinate(self, state: CollaborationState) -> CollaborationDecision:
        actors = self._actors(state.world_state)
        completed = {
            item.work_item_id
            for item in state.work_items
            if item.status is WorkStatus.COMPLETE
        }
        active_actors = {
            item.assigned_actor_id
            for item in state.work_items
            if item.status in {WorkStatus.ASSIGNED, WorkStatus.IN_PROGRESS}
            and item.assigned_actor_id is not None
        }
        occupied_resources = {
            resource_id
            for item in state.work_items
            if item.status in {WorkStatus.ASSIGNED, WorkStatus.IN_PROGRESS}
            for resource_id in item.resource_ids
        }
        assignments: list[ActorAssignment] = []
        conflicts: list[CollaborationConflict] = []
        updated_items: list[WorkItem] = []
        resource_owners = dict(state.resource_owners)
        trace: list[str] = []

        for item in state.work_items:
            if item.status is not WorkStatus.PENDING:
                updated_items.append(item)
                continue
            missing_dependencies = [
                dependency for dependency in item.dependency_ids if dependency not in completed
            ]
            if missing_dependencies:
                updated_items.append(item)
                trace.append(
                    f"{item.work_item_id} waits for dependencies {missing_dependencies}"
                )
                continue
            capability_candidates = [
                actor
                for actor in actors.values()
                if self._available(actor)
                and actor.entity_id not in active_actors
                and set(item.required_capabilities).issubset(actor.capabilities)
            ]
            candidates = capability_candidates
            blocked_resources = tuple(
                sorted(set(item.resource_ids) & occupied_resources)
            )
            if item.resource_ids:
                candidates = [
                    actor
                    for actor in candidates
                    if all(resource not in occupied_resources for resource in item.resource_ids)
                ]
            if not candidates:
                conflict_kind = (
                    ConflictKind.RESOURCE
                    if capability_candidates and blocked_resources
                    else ConflictKind.CAPABILITY
                )
                reason = (
                    "required exclusive resources are already active"
                    if conflict_kind is ConflictKind.RESOURCE
                    else "no available safe actor satisfies required capabilities"
                )
                updated_items.append(item)
                conflicts.append(
                    CollaborationConflict(
                        conflict_id=f"unassigned:{item.work_item_id}",
                        kind=conflict_kind,
                        work_item_ids=(item.work_item_id,),
                        actor_ids=tuple(
                            actor.entity_id for actor in capability_candidates
                        ),
                        resource_ids=(
                            blocked_resources
                            if conflict_kind is ConflictKind.RESOURCE
                            else item.resource_ids
                        ),
                        reason=reason,
                    )
                )
                trace.append(f"{item.work_item_id} has no eligible actor")
                continue
            selected = min(candidates, key=self._assignment_key)
            assignment = ActorAssignment(
                work_item_id=item.work_item_id,
                actor_id=selected.entity_id,
                resource_ids=item.resource_ids,
                rationale=(
                    f"required capabilities={sorted(item.required_capabilities)}",
                    f"actor capabilities={sorted(selected.capabilities)}",
                    f"assignment_cost={self._assignment_cost(selected)}",
                    "actor is available and safe",
                ),
            )
            assignments.append(assignment)
            updated_items.append(
                replace(
                    item,
                    status=WorkStatus.ASSIGNED,
                    assigned_actor_id=selected.entity_id,
                )
            )
            active_actors.add(selected.entity_id)
            occupied_resources.update(item.resource_ids)
            for resource_id in item.resource_ids:
                resource_owners[resource_id] = selected.entity_id
            trace.append(f"assigned {item.work_item_id} to {selected.entity_id}")

        updated_state = replace(
            state,
            work_items=tuple(updated_items),
            resource_owners=resource_owners,
        )
        if all(item.status is WorkStatus.COMPLETE for item in updated_items):
            status = TaskStatus.COMPLETE
        elif assignments or any(
            item.status in {WorkStatus.ASSIGNED, WorkStatus.IN_PROGRESS}
            for item in updated_items
        ):
            status = TaskStatus.INCOMPLETE
        elif conflicts:
            status = TaskStatus.BLOCKED
        else:
            status = TaskStatus.INCOMPLETE
        return CollaborationDecision(
            state=updated_state,
            assignments=tuple(assignments),
            conflicts=tuple(conflicts),
            status=status,
            trace=tuple(trace),
        )

    def detect_conflicts(
        self,
        state: CollaborationState,
        proposals: Sequence[ActorAssignment],
    ) -> tuple[CollaborationConflict, ...]:
        actors = self._actors(state.world_state)
        work_by_id = {item.work_item_id: item for item in state.work_items}
        conflicts: list[CollaborationConflict] = []
        for proposal in proposals:
            actor = actors.get(proposal.actor_id)
            work = work_by_id.get(proposal.work_item_id)
            if actor is None or work is None:
                conflicts.append(
                    CollaborationConflict(
                        conflict_id=f"invalid:{proposal.work_item_id}:{proposal.actor_id}",
                        kind=ConflictKind.AVAILABILITY,
                        work_item_ids=(proposal.work_item_id,),
                        actor_ids=(proposal.actor_id,),
                        resource_ids=proposal.resource_ids,
                        reason="proposal references unknown work or actor",
                    )
                )
                continue
            if not self._available(actor):
                kind = (
                    ConflictKind.SAFETY
                    if actor.properties.get("safe") is False
                    else ConflictKind.AVAILABILITY
                )
                conflicts.append(
                    CollaborationConflict(
                        conflict_id=f"unavailable:{proposal.work_item_id}:{proposal.actor_id}",
                        kind=kind,
                        work_item_ids=(proposal.work_item_id,),
                        actor_ids=(proposal.actor_id,),
                        resource_ids=proposal.resource_ids,
                        reason="assigned actor is unavailable or unsafe",
                    )
                )
            if not set(work.required_capabilities).issubset(actor.capabilities):
                conflicts.append(
                    CollaborationConflict(
                        conflict_id=f"capability:{proposal.work_item_id}:{proposal.actor_id}",
                        kind=ConflictKind.CAPABILITY,
                        work_item_ids=(proposal.work_item_id,),
                        actor_ids=(proposal.actor_id,),
                        resource_ids=proposal.resource_ids,
                        reason="actor lacks a required capability",
                    )
                )

        for index, left in enumerate(proposals):
            for right in proposals[index + 1 :]:
                if left.actor_id == right.actor_id:
                    conflicts.append(
                        CollaborationConflict(
                            conflict_id=f"actor:{left.work_item_id}:{right.work_item_id}",
                            kind=ConflictKind.ACTOR,
                            work_item_ids=(left.work_item_id, right.work_item_id),
                            actor_ids=(left.actor_id,),
                            resource_ids=(),
                            reason="one actor is assigned simultaneous exclusive work",
                        )
                    )
                shared_resources = tuple(
                    sorted(set(left.resource_ids) & set(right.resource_ids))
                )
                if shared_resources:
                    conflicts.append(
                        CollaborationConflict(
                            conflict_id=f"resource:{left.work_item_id}:{right.work_item_id}",
                            kind=ConflictKind.RESOURCE,
                            work_item_ids=(left.work_item_id, right.work_item_id),
                            actor_ids=(left.actor_id, right.actor_id),
                            resource_ids=shared_resources,
                            reason="concurrent work requests an exclusive shared resource",
                        )
                    )
        return tuple(conflicts)

    def revise_unavailable(
        self, state: CollaborationState, actor_id: str
    ) -> CollaborationDecision:
        actors = self._actors(state.world_state)
        failed_actor = actors.get(actor_id)
        if failed_actor is None:
            raise ContractValidationError("unavailable actor is not in shared state")
        if self._available(failed_actor):
            raise ContractValidationError("actor is still marked available and safe")

        assignments: list[ActorAssignment] = []
        conflicts: list[CollaborationConflict] = []
        handoffs: list[Handoff] = list(state.handoffs)
        updated_items: list[WorkItem] = []
        resource_owners = dict(state.resource_owners)
        trace: list[str] = []
        used_actors = {
            item.assigned_actor_id
            for item in state.work_items
            if item.assigned_actor_id is not None
            and item.assigned_actor_id != actor_id
            and item.status in {WorkStatus.ASSIGNED, WorkStatus.IN_PROGRESS}
        }

        for item in state.work_items:
            if item.assigned_actor_id != actor_id or item.status not in {
                WorkStatus.ASSIGNED,
                WorkStatus.IN_PROGRESS,
            }:
                updated_items.append(item)
                continue
            replacements = [
                actor
                for actor in actors.values()
                if actor.entity_id != actor_id
                and actor.entity_id not in used_actors
                and self._available(actor)
                and set(item.required_capabilities).issubset(actor.capabilities)
            ]
            if not replacements:
                updated_items.append(
                    replace(
                        item,
                        status=WorkStatus.BLOCKED,
                        assigned_actor_id=None,
                    )
                )
                conflicts.append(
                    CollaborationConflict(
                        conflict_id=f"handoff-blocked:{item.work_item_id}",
                        kind=ConflictKind.AVAILABILITY,
                        work_item_ids=(item.work_item_id,),
                        actor_ids=(actor_id,),
                        resource_ids=item.resource_ids,
                        reason="no replacement actor can preserve the active work",
                    )
                )
                trace.append(f"blocked {item.work_item_id}; no replacement actor")
                continue
            replacement = min(replacements, key=self._assignment_key)
            handoff = Handoff(
                handoff_id=f"handoff:{item.work_item_id}:{actor_id}:{replacement.entity_id}",
                work_item_id=item.work_item_id,
                from_actor_id=actor_id,
                to_actor_id=replacement.entity_id,
                progress=item.progress,
                uncertainties=(*state.shared_uncertainties, *item.uncertainties),
                remaining_constraint_ids=item.remaining_constraint_ids,
                resource_ids=item.resource_ids,
                reason="assigned actor became unavailable or unsafe",
            )
            handoffs.append(handoff)
            assignments.append(
                ActorAssignment(
                    work_item_id=item.work_item_id,
                    actor_id=replacement.entity_id,
                    resource_ids=item.resource_ids,
                    rationale=(
                        f"handoff from unavailable actor {actor_id}",
                        f"preserved progress={item.progress}",
                        f"required capabilities={sorted(item.required_capabilities)}",
                    ),
                )
            )
            updated_items.append(
                replace(item, assigned_actor_id=replacement.entity_id)
            )
            for resource_id in item.resource_ids:
                if resource_owners.get(resource_id) == actor_id:
                    resource_owners[resource_id] = replacement.entity_id
            used_actors.add(replacement.entity_id)
            trace.append(
                f"handed off {item.work_item_id} from {actor_id} to {replacement.entity_id}"
            )

        revised_state = replace(
            state,
            work_items=tuple(updated_items),
            resource_owners=resource_owners,
            handoffs=tuple(handoffs),
        )
        if conflicts and not assignments:
            status = TaskStatus.BLOCKED
        else:
            status = TaskStatus.INCOMPLETE
        return CollaborationDecision(
            state=revised_state,
            assignments=tuple(assignments),
            conflicts=tuple(conflicts),
            status=status,
            trace=tuple(trace),
        )

    @staticmethod
    def _actors(state: State) -> dict[str, Entity]:
        entities = {entity.entity_id: entity for entity in state.entities}
        return {actor_id: entities[actor_id] for actor_id in state.actor_ids}

    @staticmethod
    def _available(actor: Entity) -> bool:
        return actor.properties.get("available", True) is True and actor.properties.get(
            "safe", True
        ) is True

    @staticmethod
    def _assignment_cost(actor: Entity) -> float:
        value = actor.properties.get("assignment_cost", 0.0)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ContractValidationError("actor assignment_cost must be numeric")
        result = float(value)
        if not isfinite(result) or result < 0.0:
            raise ContractValidationError("actor assignment_cost must be finite and non-negative")
        return result

    @classmethod
    def _assignment_key(cls, actor: Entity) -> tuple[float, int, str]:
        return (
            cls._assignment_cost(actor),
            len(actor.capabilities),
            actor.entity_id,
        )
