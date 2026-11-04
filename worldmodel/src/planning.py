"""Narrow candidate-future comparison for Round 03.

This module plans only over caller-provided one-step actions. It is not a
general action generator, long-horizon planner, policy, or optimizer.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from math import isfinite, sqrt
from typing import Any, Iterable, Sequence

from .contracts import Action, ContractValidationError, Entity, State, Task, TaskStatus
from .grounding import (
    DecisionStatus,
    GroundedTransitionResult,
    KinematicTransitionModel,
    Quantity,
    Dimension,
    position_from_result,
)


class FutureDisposition(str, Enum):
    VIABLE = "viable"
    REJECTED_UNSAFE = "rejected_unsafe"
    REJECTED_BLOCKED = "rejected_blocked"
    REJECTED_INVALID = "rejected_invalid"
    DOMINATED = "dominated"


@dataclass(frozen=True, slots=True)
class PlanningWeights:
    goal_distance: float = 1.0
    action_cost: float = 1.0
    action_risk: float = 2.0
    uncertainty: float = 2.0
    uncertain_status: float = 1.0

    def __post_init__(self) -> None:
        for name in (
            "goal_distance",
            "action_cost",
            "action_risk",
            "uncertainty",
            "uncertain_status",
        ):
            value = getattr(self, name)
            if not isfinite(value) or value < 0.0:
                raise ContractValidationError(
                    f"planning weight {name} must be finite and non-negative"
                )


@dataclass(frozen=True, slots=True)
class CandidateFuture:
    action: Action
    disposition: FutureDisposition
    transition_result: GroundedTransitionResult | None
    task_status: TaskStatus
    goal_distance_si: float | None
    expected_cost: float | None
    expected_risk: float | None
    uncertainty_penalty: float | None
    score: float | None
    reasons: tuple[str, ...]
    dominated_by_action_id: str | None = None

    @property
    def selectable(self) -> bool:
        return self.disposition is FutureDisposition.VIABLE and self.score is not None

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action.to_dict(),
            "disposition": self.disposition.value,
            "transition_result": (
                None if self.transition_result is None else self.transition_result.to_dict()
            ),
            "task_status": self.task_status.value,
            "goal_distance_si": self.goal_distance_si,
            "expected_cost": self.expected_cost,
            "expected_risk": self.expected_risk,
            "uncertainty_penalty": self.uncertainty_penalty,
            "score": self.score,
            "reasons": list(self.reasons),
            "dominated_by_action_id": self.dominated_by_action_id,
        }


@dataclass(frozen=True, slots=True)
class PlanDecision:
    selected_action_id: str | None
    selected_future: CandidateFuture | None
    candidates: tuple[CandidateFuture, ...]
    task_status: TaskStatus
    previous_action_id: str | None
    selection_changed: bool
    trace: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "selected_action_id": self.selected_action_id,
            "selected_future": (
                None if self.selected_future is None else self.selected_future.to_dict()
            ),
            "candidates": [candidate.to_dict() for candidate in self.candidates],
            "task_status": self.task_status.value,
            "previous_action_id": self.previous_action_id,
            "selection_changed": self.selection_changed,
            "trace": list(self.trace),
        }


@dataclass(frozen=True, slots=True)
class GoalSpecification:
    entity_id: str
    position_si: tuple[float, ...]
    tolerance_si: float
    frame: str


class CandidatePlanner:
    """Compare one-step futures produced by a grounded transition model."""

    def __init__(
        self,
        transition_model: KinematicTransitionModel | None = None,
        weights: PlanningWeights | None = None,
    ) -> None:
        self._transition_model = transition_model or KinematicTransitionModel()
        self._weights = weights or PlanningWeights()

    def decide(
        self,
        state: State,
        task: Task,
        actions: Sequence[Action],
        *,
        previous: PlanDecision | None = None,
    ) -> PlanDecision:
        if len(actions) < 3:
            raise ContractValidationError("planning requires at least three candidate actions")
        action_ids = [action.action_id for action in actions]
        if len(action_ids) != len(set(action_ids)):
            raise ContractValidationError("candidate action identifiers must be unique")
        goal = self._goal(task)
        candidates = [self._evaluate(state, task, goal, action) for action in actions]
        candidates = self._mark_dominated(candidates)
        selectable = [candidate for candidate in candidates if candidate.selectable]
        selected = min(selectable, key=lambda item: (item.score, item.action.action_id)) if selectable else None

        if selected is None:
            if any(
                candidate.disposition is FutureDisposition.REJECTED_UNSAFE
                for candidate in candidates
            ):
                task_status = TaskStatus.UNSAFE
            elif any(
                candidate.disposition is FutureDisposition.REJECTED_BLOCKED
                for candidate in candidates
            ):
                task_status = TaskStatus.BLOCKED
            else:
                task_status = TaskStatus.FAILED
        else:
            task_status = selected.task_status

        previous_action_id = None if previous is None else previous.selected_action_id
        selected_action_id = None if selected is None else selected.action.action_id
        changed = previous is not None and selected_action_id != previous_action_id
        trace = [
            f"evaluated {len(candidates)} caller-provided one-step candidates",
            f"goal entity={goal.entity_id}, tolerance_si={goal.tolerance_si}",
        ]
        for candidate in candidates:
            trace.append(
                f"{candidate.action.action_id}: disposition={candidate.disposition.value}, "
                f"score={candidate.score}, reasons={' | '.join(candidate.reasons)}"
            )
        if selected is None:
            trace.append("no selectable future remains")
        else:
            trace.append(
                f"selected {selected.action.action_id} by minimum declared scalar score"
            )
        if previous is not None:
            trace.append(
                f"previous={previous_action_id}, current={selected_action_id}, changed={changed}"
            )
        return PlanDecision(
            selected_action_id=selected_action_id,
            selected_future=selected,
            candidates=tuple(candidates),
            task_status=task_status,
            previous_action_id=previous_action_id,
            selection_changed=changed,
            trace=tuple(trace),
        )

    def _goal(self, task: Task) -> GoalSpecification:
        entity_id = task.goal.get("target_entity_id")
        position = task.goal.get("position")
        tolerance = task.goal.get("tolerance")
        if not isinstance(entity_id, str) or not entity_id:
            raise ContractValidationError("task goal requires target_entity_id")
        if not isinstance(position, Quantity):
            raise ContractValidationError("task goal position must be a Quantity")
        if position.dimension is not Dimension.LENGTH or not position.is_vector:
            raise ContractValidationError("task goal position must be a length vector")
        if not isinstance(tolerance, Quantity):
            raise ContractValidationError("task goal tolerance must be a Quantity")
        if tolerance.dimension is not Dimension.LENGTH or tolerance.is_vector:
            raise ContractValidationError("task goal tolerance must be scalar length")
        position_value = position.si_value()
        tolerance_value = tolerance.si_value()
        assert isinstance(position_value, tuple)
        assert isinstance(tolerance_value, float)
        if tolerance_value < 0.0:
            raise ContractValidationError("task goal tolerance must be non-negative")
        return GoalSpecification(
            entity_id=entity_id,
            position_si=position_value,
            tolerance_si=tolerance_value,
            frame=position.frame or "",
        )

    def _evaluate(
        self,
        state: State,
        task: Task,
        goal: GoalSpecification,
        action: Action,
    ) -> CandidateFuture:
        precondition_failure = self._precondition_failure(state, action)
        if precondition_failure is not None:
            return CandidateFuture(
                action=action,
                disposition=FutureDisposition.REJECTED_BLOCKED,
                transition_result=None,
                task_status=TaskStatus.BLOCKED,
                goal_distance_si=None,
                expected_cost=action.expected_cost,
                expected_risk=action.expected_risk,
                uncertainty_penalty=None,
                score=None,
                reasons=(precondition_failure,),
            )
        result = self._transition_model.predict(state, action)
        if result.status is DecisionStatus.BLOCKED:
            return CandidateFuture(
                action=action,
                disposition=FutureDisposition.REJECTED_BLOCKED,
                transition_result=result,
                task_status=TaskStatus.BLOCKED,
                goal_distance_si=None,
                expected_cost=action.expected_cost,
                expected_risk=action.expected_risk,
                uncertainty_penalty=None,
                score=None,
                reasons=tuple(result.trace),
            )
        if result.status is DecisionStatus.UNSAFE:
            return CandidateFuture(
                action=action,
                disposition=FutureDisposition.REJECTED_UNSAFE,
                transition_result=result,
                task_status=TaskStatus.UNSAFE,
                goal_distance_si=None,
                expected_cost=action.expected_cost,
                expected_risk=action.expected_risk,
                uncertainty_penalty=None,
                score=None,
                reasons=("grounded transition violates an active safety constraint",),
            )
        try:
            predicted = position_from_result(result, goal.entity_id)
        except (ContractValidationError, StopIteration) as error:
            return CandidateFuture(
                action=action,
                disposition=FutureDisposition.REJECTED_INVALID,
                transition_result=result,
                task_status=TaskStatus.FAILED,
                goal_distance_si=None,
                expected_cost=action.expected_cost,
                expected_risk=action.expected_risk,
                uncertainty_penalty=None,
                score=None,
                reasons=(f"cannot evaluate task goal: {error}",),
            )
        if len(predicted) != len(goal.position_si):
            return CandidateFuture(
                action=action,
                disposition=FutureDisposition.REJECTED_INVALID,
                transition_result=result,
                task_status=TaskStatus.FAILED,
                goal_distance_si=None,
                expected_cost=action.expected_cost,
                expected_risk=action.expected_risk,
                uncertainty_penalty=None,
                score=None,
                reasons=("predicted and goal position dimensions differ",),
            )
        distance = sqrt(
            sum(
                (predicted_value - goal_value) ** 2
                for predicted_value, goal_value in zip(
                    predicted, goal.position_si, strict=True
                )
            )
        )
        cost = action.expected_cost if action.expected_cost is not None else 0.0
        risk = action.expected_risk if action.expected_risk is not None else 0.0
        uncertainty_penalty = 1.0 - result.confidence
        score = (
            self._weights.goal_distance * distance
            + self._weights.action_cost * cost
            + self._weights.action_risk * risk
            + self._weights.uncertainty * uncertainty_penalty
            + (
                self._weights.uncertain_status
                if result.status is DecisionStatus.UNCERTAIN
                else 0.0
            )
        )
        if distance <= goal.tolerance_si:
            status = TaskStatus.COMPLETE
        elif result.status is DecisionStatus.UNCERTAIN:
            status = TaskStatus.UNCERTAIN
        else:
            status = TaskStatus.INCOMPLETE
        reasons = (
            f"goal_distance_si={distance:.12g}",
            f"expected_cost={cost:.12g}",
            f"expected_risk={risk:.12g}",
            f"transition_confidence={result.confidence:.12g}",
            f"uncertain_status={result.status is DecisionStatus.UNCERTAIN}",
            f"score={score:.12g}",
        )
        return CandidateFuture(
            action=action,
            disposition=FutureDisposition.VIABLE,
            transition_result=result,
            task_status=status,
            goal_distance_si=distance,
            expected_cost=cost,
            expected_risk=risk,
            uncertainty_penalty=uncertainty_penalty,
            score=score,
            reasons=reasons,
        )

    @staticmethod
    def _precondition_failure(state: State, action: Action) -> str | None:
        entities = {entity.entity_id: entity for entity in state.entities}
        actor = entities.get(action.actor_id)
        if actor is None:
            return "actor is absent from state"
        for precondition in action.preconditions:
            if precondition.startswith("capability:"):
                capability = precondition.partition(":")[2]
                if not capability:
                    return "empty capability precondition"
                if capability not in actor.capabilities:
                    return f"actor lacks required capability {capability!r}"
            else:
                return f"unsupported precondition cannot be verified: {precondition!r}"
        return None

    @staticmethod
    def _mark_dominated(candidates: list[CandidateFuture]) -> list[CandidateFuture]:
        result = list(candidates)
        for index, candidate in enumerate(candidates):
            if not candidate.selectable:
                continue
            for other in candidates:
                if other is candidate or not other.selectable:
                    continue
                assert candidate.goal_distance_si is not None
                assert candidate.expected_cost is not None
                assert candidate.expected_risk is not None
                assert other.goal_distance_si is not None
                assert other.expected_cost is not None
                assert other.expected_risk is not None
                no_worse = (
                    other.goal_distance_si <= candidate.goal_distance_si
                    and other.expected_cost <= candidate.expected_cost
                    and other.expected_risk <= candidate.expected_risk
                    and (other.uncertainty_penalty or 0.0)
                    <= (candidate.uncertainty_penalty or 0.0)
                )
                strictly_better = (
                    other.goal_distance_si < candidate.goal_distance_si
                    or other.expected_cost < candidate.expected_cost
                    or other.expected_risk < candidate.expected_risk
                    or (other.uncertainty_penalty or 0.0)
                    < (candidate.uncertainty_penalty or 0.0)
                )
                if no_worse and strictly_better:
                    result[index] = replace(
                        candidate,
                        disposition=FutureDisposition.DOMINATED,
                        score=None,
                        reasons=(
                            *candidate.reasons,
                            f"dominated by {other.action.action_id}",
                        ),
                        dominated_by_action_id=other.action.action_id,
                    )
                    break
        return result
