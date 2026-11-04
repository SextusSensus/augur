"""Round 03 Gauntlet harness for candidate futures and plan revision."""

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
    Action,
    CandidatePlanner,
    Constraint,
    ConstraintKind,
    ContractValidationError,
    Dimension,
    Entity,
    FutureDisposition,
    Quantity,
    PlanningWeights,
    State,
    Task,
    TaskStatus,
)


@dataclass
class CaseResult:
    name: str
    passed: bool
    evidence: dict[str, Any]
    error: str | None = None


def q(
    name: str,
    value: float | tuple[float, float],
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


def forbidden_box() -> Constraint:
    return Constraint(
        constraint_id="forbidden-zone",
        kind=ConstraintKind.SAFETY,
        description="The object must not enter this region.",
        parameters={
            "constraint_type": "forbidden_box",
            "minimum": q(
                "hazard_minimum", (0.70, -0.10), "m", Dimension.LENGTH, frame="world"
            ),
            "maximum": q(
                "hazard_maximum", (0.80, 0.10), "m", Dimension.LENGTH, frame="world"
            ),
        },
    )


def make_state(*, uncertainty_m: float | None = None) -> State:
    robot = Entity(
        entity_id="robot-01",
        entity_type="robot",
        properties={},
        capabilities=("translate",),
    )
    block = Entity(
        entity_id="block-01",
        entity_type="rigid_object",
        properties={
            "position": q(
                "block_position",
                (0.0, 0.0),
                "m",
                Dimension.LENGTH,
                frame="world",
                uncertainty_std=uncertainty_m,
            )
        },
    )
    return State(
        state_id="planning-state-known" if uncertainty_m is None else "planning-state-noisy",
        timestamp=0.0,
        entities=(robot, block),
        relations=(),
        quantities={},
        constraints=(forbidden_box(),),
        actor_ids=(robot.entity_id,),
        provenance=("round-03-fixture",),
    )


def make_task(tolerance_m: float = 0.01) -> Task:
    return Task(
        task_id="move-block-to-goal",
        goal={
            "target_entity_id": "block-01",
            "position": q(
                "target_position", (1.0, 0.0), "m", Dimension.LENGTH, frame="world"
            ),
            "tolerance": q("target_tolerance", tolerance_m, "m", Dimension.LENGTH),
        },
        success_criteria=("block position is inside goal tolerance",),
        failure_criteria=("no selectable future",),
        safety_criteria=("forbidden-zone is not entered",),
        actor_ids=("robot-01",),
        resource_ids=("block-01",),
        status=TaskStatus.INCOMPLETE,
        objective={"name": "weighted goal distance, cost, risk, and uncertainty"},
    )


def action(
    action_id: str,
    displacement_x_m: float,
    *,
    cost: float,
    risk: float = 0.0,
    capability: str = "translate",
) -> Action:
    return Action(
        action_id=action_id,
        actor_id="robot-01",
        verb="translate",
        target_ids=("block-01",),
        parameters={
            "displacement": q(
                "command_displacement",
                (displacement_x_m, 0.0),
                "m",
                Dimension.LENGTH,
                frame="world",
            ),
            "duration": q("command_duration", 1.0, "s", Dimension.TIME),
        },
        preconditions=(f"capability:{capability}",),
        expected_cost=cost,
        expected_risk=risk,
    )


def candidate_actions() -> tuple[Action, ...]:
    # Ordering intentionally makes the first-action baseline unsafe.
    return (
        action("unsafe-long", 0.75, cost=0.01),
        action("short-safe", 0.20, cost=0.02),
        action("preferred-progress", 0.40, cost=0.05),
        action("blocked-lift", 0.90, cost=0.01, capability="lift"),
        action("dominated-short", 0.20, cost=0.20, risk=0.10),
    )


def by_id(decision: Any) -> dict[str, Any]:
    return {candidate.action.action_id: candidate for candidate in decision.candidates}


def check_multiple_futures_and_rejections() -> dict[str, Any]:
    decision = CandidatePlanner().decide(make_state(), make_task(), candidate_actions())
    candidates = by_id(decision)
    assert len(candidates) == 5
    assert decision.selected_action_id == "preferred-progress"
    assert candidates["unsafe-long"].disposition is FutureDisposition.REJECTED_UNSAFE
    assert candidates["blocked-lift"].disposition is FutureDisposition.REJECTED_BLOCKED
    assert candidates["dominated-short"].disposition is FutureDisposition.DOMINATED
    assert candidates["short-safe"].disposition is FutureDisposition.VIABLE
    assert candidates["preferred-progress"].disposition is FutureDisposition.VIABLE
    assert candidates["unsafe-long"].task_status is TaskStatus.UNSAFE
    assert candidates["blocked-lift"].task_status is TaskStatus.BLOCKED
    return decision.to_dict()


def check_task_scoring_and_explanation() -> dict[str, Any]:
    decision = CandidatePlanner().decide(make_state(), make_task(), candidate_actions())
    candidates = by_id(decision)
    preferred = candidates["preferred-progress"]
    short = candidates["short-safe"]
    assert preferred.goal_distance_si == 0.6
    assert short.goal_distance_si == 0.8
    assert preferred.score is not None and short.score is not None
    assert preferred.score < short.score
    assert decision.trace
    trace = "\n".join(decision.trace)
    for required in (
        "goal entity=block-01",
        "rejected_unsafe",
        "rejected_blocked",
        "dominated",
        "selected preferred-progress",
    ):
        assert required in trace
    return {
        "selected_action_id": decision.selected_action_id,
        "preferred_score": preferred.score,
        "short_score": short.score,
        "preferred_reasons": preferred.reasons,
        "decision_trace": decision.trace,
        "score_definition": (
            "goal_distance + action_cost + 2*risk + 2*(1-confidence) "
            "+ uncertain_status_penalty"
        ),
    }


def check_plan_revision_from_uncertainty() -> dict[str, Any]:
    planner = CandidatePlanner()
    initial = planner.decide(make_state(), make_task(), candidate_actions())
    revised = planner.decide(
        make_state(uncertainty_m=0.35),
        make_task(),
        candidate_actions(),
        previous=initial,
    )
    initial_candidates = by_id(initial)
    revised_candidates = by_id(revised)
    assert initial.selected_action_id == "preferred-progress"
    assert revised.selected_action_id == "short-safe"
    assert revised.selection_changed
    assert revised.previous_action_id == initial.selected_action_id
    assert (
        initial_candidates["preferred-progress"].task_status
        is TaskStatus.INCOMPLETE
    )
    assert revised_candidates["preferred-progress"].task_status is TaskStatus.UNCERTAIN
    assert (
        revised_candidates["preferred-progress"].transition_result is not None
        and revised_candidates["preferred-progress"].transition_result.confidence <= 0.5
    )
    return {
        "initial": initial.to_dict(),
        "revised": revised.to_dict(),
        "cause": (
            "The new 0.35 m position uncertainty overlaps the forbidden region "
            "for preferred-progress, adding uncertainty and status penalties."
        ),
    }


def check_baselines() -> dict[str, Any]:
    actions = candidate_actions()
    decision = CandidatePlanner().decide(make_state(), make_task(), actions)
    candidates = by_id(decision)

    first_action = candidates[actions[0].action_id]
    lowest_cost_action = min(actions, key=lambda candidate: candidate.expected_cost or 0.0)
    lowest_cost = candidates[lowest_cost_action.action_id]
    selected = decision.selected_future
    assert selected is not None
    assert first_action.disposition is FutureDisposition.REJECTED_UNSAFE
    assert lowest_cost.disposition in {
        FutureDisposition.REJECTED_UNSAFE,
        FutureDisposition.REJECTED_BLOCKED,
    }
    assert selected.disposition is FutureDisposition.VIABLE

    viable_lowest_cost = candidates["short-safe"]
    assert viable_lowest_cost.score is not None and selected.score is not None
    assert selected.score < viable_lowest_cost.score
    return {
        "planner_selected": selected.action.action_id,
        "planner_selected_score": selected.score,
        "first_action_baseline": {
            "action_id": first_action.action.action_id,
            "disposition": first_action.disposition.value,
            "unsafe": True,
        },
        "lowest_raw_cost_baseline": {
            "action_id": lowest_cost.action.action_id,
            "disposition": lowest_cost.disposition.value,
            "selectable": lowest_cost.selectable,
        },
        "lowest_cost_viable_baseline": {
            "action_id": viable_lowest_cost.action.action_id,
            "score": viable_lowest_cost.score,
        },
        "planner_beats_viable_baseline_on_declared_score": True,
    }


def check_completion_status() -> dict[str, Any]:
    complete_action = action("reach-goal", 1.0, cost=0.5)
    alternatives = (
        complete_action,
        action("partial-a", 0.1, cost=0.01),
        action("partial-b", 0.2, cost=0.01),
    )
    state_without_hazard = replace(make_state(), constraints=())
    decision = CandidatePlanner().decide(
        state_without_hazard, make_task(tolerance_m=0.001), alternatives
    )
    assert decision.selected_action_id == "reach-goal"
    assert decision.task_status is TaskStatus.COMPLETE
    assert decision.selected_future is not None
    assert decision.selected_future.goal_distance_si == 0.0
    return decision.to_dict()


def check_invalid_and_no_selectable_cases() -> dict[str, Any]:
    planner = CandidatePlanner()
    rejected: list[str] = []
    try:
        planner.decide(make_state(), make_task(), candidate_actions()[:2])
    except ContractValidationError:
        rejected.append("fewer than three candidates")
    else:
        raise AssertionError("planner accepted fewer than three candidates")

    invalid_task = replace(make_task(), goal={"target_entity_id": "block-01"})
    try:
        planner.decide(make_state(), invalid_task, candidate_actions())
    except ContractValidationError:
        rejected.append("untyped goal")
    else:
        raise AssertionError("planner accepted an untyped goal")

    try:
        PlanningWeights(goal_distance=float("nan"))
    except ContractValidationError:
        rejected.append("non-finite planning weight")
    else:
        raise AssertionError("planner accepted a non-finite weight")

    no_selectable_actions = (
        action("unsafe-a", 0.72, cost=0.1),
        action("unsafe-b", 0.74, cost=0.1),
        action("blocked", 0.2, cost=0.1, capability="lift"),
    )
    decision = planner.decide(make_state(), make_task(), no_selectable_actions)
    assert decision.selected_action_id is None
    assert decision.task_status is TaskStatus.UNSAFE
    assert any(
        candidate.disposition is FutureDisposition.REJECTED_BLOCKED
        for candidate in decision.candidates
    )
    assert any(
        candidate.disposition is FutureDisposition.REJECTED_UNSAFE
        for candidate in decision.candidates
    )
    return {
        "rejected_inputs": rejected,
        "no_selectable_decision": decision.to_dict(),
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
        ("multiple_futures_and_distinct_rejections", check_multiple_futures_and_rejections),
        ("task_scoring_and_counterfactual_trace", check_task_scoring_and_explanation),
        ("plan_revision_after_uncertainty_change", check_plan_revision_from_uncertainty),
        ("baseline_comparison", check_baselines),
        ("task_completion_status", check_completion_status),
        ("invalid_and_no_selectable_cases", check_invalid_and_no_selectable_cases),
    )
    results = [run_case(name, function) for name, function in checks]
    passed = all(result.passed for result in results)
    evidence = {
        "round": "03",
        "name": "Candidate Futures And Plan Revision",
        "generated_at": datetime.now(UTC).isoformat(),
        "python_version": sys.version,
        "command": "python worldmodel/experiments/03_planning_harness.py",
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
            "the planner compares at least three grounded candidate futures",
            "unsafe, blocked, invalid, dominated, and viable states are distinct",
            "selection uses task distance, cost, risk, confidence, and uncertainty status",
            "the selected action changes after a relevant uncertainty change",
            "counterfactual traces preserve scores and rejection reasons",
            "task completion and no-selectable outcomes are explicit",
            "the selected safe candidate outperforms declared one-step baselines",
        ],
        "does_not_prove": [
            "candidate action generation",
            "multi-step or long-horizon planning",
            "learned value, policy, or world dynamics",
            "general optimization or robustness",
            "real robot planning or control",
            "collaboration or frontier comparability",
        ],
    }
    path = WORLD_MODEL_ROOT / "data" / "round-03-planning.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"ROUND_03_STATUS: {evidence['status']}")
    print(f"checks: {evidence['summary']}")
    print(f"evidence: {path.relative_to(REPOSITORY_ROOT)}")
    for result in results:
        print(f"- {'PASS' if result.passed else 'FAIL'}: {result.name}")
        if result.error:
            print(f"  {result.error}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
