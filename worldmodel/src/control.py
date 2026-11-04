"""Learned-model receding-horizon planning and closed-loop benchmark control."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, replace
from enum import Enum
from typing import Any, Callable, Mapping, Sequence

from .contracts import Action, ContractValidationError, Observation, Outcome, State, TaskStatus
from .datasets import Trajectory, TrajectoryStep
from .grounding import Dimension, Quantity
from .learning import _action_vector, _position
from .probabilistic import CalibratedDynamicsEnsemble, CalibratedPrediction, _advance_state


class CandidateDisposition(str, Enum):
    VIABLE = "viable"
    UNSAFE = "unsafe"
    SHIFTED = "shifted"


@dataclass(frozen=True, slots=True)
class PlannedStep:
    horizon: int
    action: Action
    predicted_position_m: tuple[float, float]
    goal_distance_m: float
    interval_radius_m: float
    ood_score: float
    disposition: CandidateDisposition
    reason: str


@dataclass(frozen=True, slots=True)
class PlanResult:
    selected_action: Action | None
    selected_sequence: tuple[Action, ...]
    selected_trace: tuple[PlannedStep, ...]
    candidate_sequence_count: int
    rejected_unsafe_count: int
    rejected_shifted_count: int
    score: float | None
    status: TaskStatus
    explanation: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _BeamNode:
    state: State
    actions: tuple[Action, ...]
    trace: tuple[PlannedStep, ...]
    accumulated_cost: float
    terminal_distance_m: float

    @property
    def score(self) -> float:
        return self.accumulated_cost + self.terminal_distance_m


def _goal_position(goal: Mapping[str, Any]) -> tuple[float, float]:
    quantity = goal.get("target_position")
    if not isinstance(quantity, Quantity) or quantity.dimension is not Dimension.LENGTH:
        raise ContractValidationError("goal target_position must be a length Quantity")
    value = quantity.si_value()
    if not isinstance(value, tuple) or len(value) != 2:
        raise ContractValidationError("goal target_position must be a 2-vector")
    return (value[0], value[1])


def _controlled_id(task_family: str) -> str:
    if task_family not in {"reach", "push"}:
        raise ContractValidationError(f"unsupported task family {task_family!r}")
    return "robot" if task_family == "reach" else "object"


def make_control_action(
    state: State,
    task_family: str,
    velocity_m_s: tuple[float, float],
    *,
    action_index: str | int,
    duration_s: float = 0.1,
) -> Action:
    if not all(math.isfinite(value) for value in velocity_m_s) or duration_s <= 0:
        raise ContractValidationError("control action must be finite with positive duration")
    return Action(
        action_id=f"control-{action_index}",
        actor_id=state.actor_ids[0],
        verb="cartesian_velocity" if task_family == "reach" else "push_velocity",
        target_ids=(_controlled_id(task_family),),
        parameters={
            "velocity": Quantity(
                name="command_velocity",
                value=velocity_m_s,
                unit="m/s",
                dimension=Dimension.VELOCITY,
                frame="world",
            ),
            "duration": Quantity(
                name="duration",
                value=duration_s,
                unit="s",
                dimension=Dimension.TIME,
            ),
        },
    )


def _proxy_step(template: TrajectoryStep, state: State, action: Action, *, suffix: str) -> TrajectoryStep:
    task = "push" if action.verb == "push_velocity" else "reach"
    controlled = _position(state, _controlled_id(task))
    velocity, duration = _action_vector(action)
    entities = []
    for entity in state.entities:
        if task == "push" and entity.entity_id == "robot":
            robot = _position(state, "robot")
            quantity = entity.properties["position"]
            entities.append(
                replace(
                    entity,
                    properties={
                        **entity.properties,
                        "position": replace(
                            quantity,
                            value=(
                                robot[0] + velocity[0] * duration,
                                robot[1] + velocity[1] * duration,
                            ),
                        ),
                    },
                )
            )
        else:
            entities.append(entity)
    placeholder = replace(
        state,
        state_id=f"{state.state_id}:placeholder:{suffix}",
        timestamp=state.timestamp + duration,
        entities=tuple(entities),
    )
    observation = Observation(
        observation_id=f"planning-observation-{suffix}",
        source="model-predictive-planner",
        timestamp=state.timestamp,
        entities=state.entities,
        quantities={},
        confidence=1.0,
        adapter_metadata={"frame": "world", "length_unit": "m", "source_kind": "planning"},
    )
    outcome = Outcome(
        outcome_id=f"planning-outcome-{suffix}",
        resulting_state=placeholder,
        task_status=TaskStatus.INCOMPLETE,
        prediction_error={},
        safety_status=TaskStatus.COMPLETE,
        uncertainties=(),
        lessons=("planning placeholder; not observed ground truth",),
    )
    return replace(
        template,
        observation=observation,
        prior_state=state,
        action=action,
        next_state=placeholder,
        outcome=outcome,
        terminal=False,
        quality_flags=("planning-proxy",),
        execution_metadata={
            **template.execution_metadata,
            "source_kind": "planning",
            "control_dt_s": _action_vector(action)[1],
        },
    )


class ModelPredictivePlanner:
    """Beam-search MPC over calibrated learned one-step dynamics."""

    def __init__(
        self,
        ensemble: CalibratedDynamicsEnsemble,
        *,
        horizon: int = 4,
        beam_width: int = 8,
        max_speed_m_s: float = 0.8,
        uncertainty_weight: float = 0.35,
        action_weight: float = 0.01,
        workspace_bounds_m: tuple[tuple[float, float], tuple[float, float]] = ((-1.0, -1.0), (1.0, 1.0)),
    ) -> None:
        if not 1 <= horizon <= 6:
            raise ContractValidationError("planner horizon must stay inside demonstrated range [1, 6]")
        if beam_width <= 0 or max_speed_m_s <= 0 or uncertainty_weight < 0 or action_weight < 0:
            raise ContractValidationError("planner parameters are invalid")
        self.ensemble = ensemble
        self.horizon = horizon
        self.beam_width = beam_width
        self.max_speed_m_s = max_speed_m_s
        self.uncertainty_weight = uncertainty_weight
        self.action_weight = action_weight
        self.workspace_bounds_m = workspace_bounds_m

    def plan(
        self,
        state: State,
        goal: Mapping[str, Any],
        task_family: str,
        template: TrajectoryStep,
        *,
        planning_cycle: int,
    ) -> PlanResult:
        target = _goal_position(goal)
        controlled_id = _controlled_id(task_family)
        initial_distance = math.dist(_position(state, controlled_id), target)
        if initial_distance <= 0.045:
            return PlanResult(
                selected_action=None,
                selected_sequence=(),
                selected_trace=(),
                candidate_sequence_count=0,
                rejected_unsafe_count=0,
                rejected_shifted_count=0,
                score=0.0,
                status=TaskStatus.COMPLETE,
                explanation=("goal already satisfied",),
            )
        beam = (_BeamNode(state=state, actions=(), trace=(), accumulated_cost=0.0, terminal_distance_m=initial_distance),)
        expanded_count = 0
        rejected_unsafe = 0
        rejected_shifted = 0
        for depth in range(1, self.horizon + 1):
            expanded: list[_BeamNode] = []
            for node_index, node in enumerate(beam):
                for action_index, action in enumerate(
                    self._candidate_actions(node.state, target, task_family, planning_cycle, depth, node_index)
                ):
                    expanded_count += 1
                    proxy = _proxy_step(template, node.state, action, suffix=f"{planning_cycle}-{depth}-{node_index}-{action_index}")
                    prediction = self.ensemble.predict(proxy)
                    disposition, reason = self._classify_prediction(prediction)
                    if disposition is CandidateDisposition.UNSAFE:
                        rejected_unsafe += 1
                        continue
                    if disposition is CandidateDisposition.SHIFTED:
                        rejected_shifted += 1
                        continue
                    predicted_state = _advance_state(
                        node.state,
                        proxy,
                        prediction.mean_position_m,
                        suffix=f"plan-{planning_cycle}-h{depth}-a{action_index}",
                    )
                    distance = math.dist(prediction.mean_position_m, target)
                    velocity, duration = _action_vector(action)
                    effort = (velocity[0] ** 2 + velocity[1] ** 2) * duration
                    stage_cost = 0.15 * distance + self.uncertainty_weight * prediction.interval_radius_m + self.action_weight * effort
                    step_trace = PlannedStep(
                        horizon=depth,
                        action=action,
                        predicted_position_m=prediction.mean_position_m,
                        goal_distance_m=distance,
                        interval_radius_m=prediction.interval_radius_m,
                        ood_score=prediction.ood_score,
                        disposition=disposition,
                        reason=reason,
                    )
                    expanded.append(
                        _BeamNode(
                            state=predicted_state,
                            actions=node.actions + (action,),
                            trace=node.trace + (step_trace,),
                            accumulated_cost=node.accumulated_cost + stage_cost,
                            terminal_distance_m=distance,
                        )
                    )
            if not expanded:
                return PlanResult(
                    selected_action=None,
                    selected_sequence=(),
                    selected_trace=(),
                    candidate_sequence_count=expanded_count,
                    rejected_unsafe_count=rejected_unsafe,
                    rejected_shifted_count=rejected_shifted,
                    score=None,
                    status=TaskStatus.BLOCKED,
                    explanation=("all candidates were unsafe or distribution-shifted",),
                )
            beam = tuple(sorted(expanded, key=lambda node: (node.score, tuple(action.action_id for action in node.actions)))[: self.beam_width])
        selected = min(beam, key=lambda node: node.score)
        return PlanResult(
            selected_action=selected.actions[0],
            selected_sequence=selected.actions,
            selected_trace=selected.trace,
            candidate_sequence_count=expanded_count,
            rejected_unsafe_count=rejected_unsafe,
            rejected_shifted_count=rejected_shifted,
            score=selected.score,
            status=TaskStatus.INCOMPLETE,
            explanation=(
                f"selected {self.horizon}-step sequence through learned calibrated dynamics",
                f"predicted terminal goal distance={selected.terminal_distance_m:.6f} m",
                "only the first action is returned for receding-horizon execution",
            ),
        )

    def _candidate_actions(
        self,
        state: State,
        target: tuple[float, float],
        task_family: str,
        planning_cycle: int,
        depth: int,
        node_index: int,
    ) -> tuple[Action, ...]:
        position = _position(state, _controlled_id(task_family))
        goal_angle = math.atan2(target[1] - position[1], target[0] - position[0])
        base_angles = [goal_angle]
        if task_family == "push":
            robot = _position(state, "robot")
            object_position = _position(state, "object")
            contact_distance = math.dist(robot, object_position)
            if contact_distance > 0.055:
                # Re-establish a close pushing configuration instead of moving
                # toward the goal while the controlled object is stationary.
                base_angles.append(
                    math.atan2(
                        object_position[1] - robot[1],
                        object_position[0] - robot[0],
                    )
                )
        actions: list[Action] = []
        offsets = (-0.60, -0.30, 0.0, 0.30, 0.60)
        speeds = (0.25, 0.50, self.max_speed_m_s)
        seen_velocities: set[tuple[float, float]] = set()
        for base_angle in base_angles:
            for offset in offsets:
                for speed in speeds:
                    velocity = (speed * math.cos(base_angle + offset), speed * math.sin(base_angle + offset))
                    key = (round(velocity[0], 9), round(velocity[1], 9))
                    if key in seen_velocities:
                        continue
                    seen_velocities.add(key)
                    actions.append(
                        make_control_action(
                            state,
                            task_family,
                            velocity,
                            action_index=f"mpc-{planning_cycle}-{depth}-{node_index}-{len(actions)}",
                        )
                    )
        actions.append(
            make_control_action(
                state,
                task_family,
                (0.0, 0.0),
                action_index=f"mpc-{planning_cycle}-{depth}-{node_index}-stop",
            )
        )
        return tuple(actions)

    def _classify_prediction(self, prediction: CalibratedPrediction) -> tuple[CandidateDisposition, str]:
        if prediction.shifted:
            return CandidateDisposition.SHIFTED, "candidate is outside calibrated feature distribution"
        minimum, maximum = self.workspace_bounds_m
        x, y = prediction.mean_position_m
        radius = prediction.interval_radius_m
        if x - radius < minimum[0] or x + radius > maximum[0] or y - radius < minimum[1] or y + radius > maximum[1]:
            return CandidateDisposition.UNSAFE, "calibrated position interval crosses workspace boundary"
        return CandidateDisposition.VIABLE, "inside shift and workspace gates"


class AnalyticalPlanningModel:
    """Misspecified unit-efficiency prior for search-controlled ablation."""

    def predict(self, step: TrajectoryStep) -> CalibratedPrediction:
        task = "push" if step.action.verb == "push_velocity" else "reach"
        current = _position(step.prior_state, _controlled_id(task))
        velocity, duration = _action_vector(step.action)
        predicted = (
            current[0] + velocity[0] * duration,
            current[1] + velocity[1] * duration,
        )
        return CalibratedPrediction(
            mean_position_m=predicted,
            member_positions_m=(predicted,),
            raw_epistemic_std_m=0.0,
            interval_radius_m=0.0,
            ood_score=0.0,
            ood_threshold=1.0,
            shifted=False,
        )


@dataclass(frozen=True, slots=True)
class EnvironmentStep:
    action: Action
    prior_state: State
    resulting_state: State
    status: TaskStatus
    goal_distance_m: float
    safety_violation: bool


class PlanarControlEnvironment:
    """Hidden deterministic ground truth used only for closed-loop evaluation."""

    def __init__(self, trajectory: Trajectory, *, max_speed_m_s: float = 0.8) -> None:
        self.task_family = trajectory.task_family
        self.state = trajectory.steps[0].prior_state
        self.goal = trajectory.steps[0].goal
        self.max_speed_m_s = max_speed_m_s
        hidden = trajectory.steps[0].execution_metadata.get("contact_efficiency")
        self._contact_efficiency = float(hidden) if self.task_family == "push" else 1.0
        self.step_index = 0

    @property
    def goal_position(self) -> tuple[float, float]:
        return _goal_position(self.goal)

    def distance_to_goal(self) -> float:
        return math.dist(_position(self.state, _controlled_id(self.task_family)), self.goal_position)

    def execute(self, action: Action) -> EnvironmentStep:
        prior = self.state
        velocity, duration = _action_vector(action)
        speed = math.hypot(*velocity)
        if speed > self.max_speed_m_s + 1e-9:
            return EnvironmentStep(action, prior, prior, TaskStatus.UNSAFE, self.distance_to_goal(), True)
        robot = _position(prior, "robot")
        displacement = (velocity[0] * duration, velocity[1] * duration)
        new_robot = (robot[0] + displacement[0], robot[1] + displacement[1])
        controlled = new_robot
        new_object: tuple[float, float] | None = None
        if self.task_family == "push":
            object_position = _position(prior, "object")
            in_contact = math.dist(robot, object_position) <= 0.08
            new_object = (
                object_position[0] + displacement[0] * self._contact_efficiency,
                object_position[1] + displacement[1] * self._contact_efficiency,
            ) if in_contact else object_position
            controlled = new_object
        unsafe = any(value < -1.0 or value > 1.0 for value in (*new_robot, *(new_object or ())))
        if unsafe:
            return EnvironmentStep(action, prior, prior, TaskStatus.UNSAFE, self.distance_to_goal(), True)
        entities = []
        for entity in prior.entities:
            if entity.entity_id == "robot":
                entities.append(self._replace_entity_position(entity, new_robot))
            elif entity.entity_id == "object" and new_object is not None:
                entities.append(self._replace_entity_position(entity, new_object))
            else:
                entities.append(entity)
        self.step_index += 1
        self.state = replace(
            prior,
            state_id=f"{prior.state_id}:executed:{self.step_index}",
            timestamp=prior.timestamp + duration,
            entities=tuple(entities),
            provenance=prior.provenance + ("closed-loop-ground-truth",),
        )
        distance = math.dist(controlled, self.goal_position)
        status = TaskStatus.COMPLETE if distance <= 0.045 else TaskStatus.INCOMPLETE
        return EnvironmentStep(action, prior, self.state, status, distance, False)

    @staticmethod
    def _replace_entity_position(entity: Any, position: tuple[float, float]) -> Any:
        quantity = entity.properties["position"]
        return replace(entity, properties={**entity.properties, "position": replace(quantity, value=position)})


@dataclass(frozen=True, slots=True)
class ClosedLoopResult:
    controller: str
    episode_id: str
    task_family: str
    status: TaskStatus
    steps: int
    final_distance_m: float
    path_length_m: float
    action_energy: float
    safety_violations: int
    replans: int
    trace: tuple[dict[str, Any], ...]


def run_closed_loop(
    trajectory: Trajectory,
    controller_name: str,
    controller: Callable[[PlanarControlEnvironment, int], Action | None],
    *,
    max_steps: int = 30,
) -> ClosedLoopResult:
    environment = PlanarControlEnvironment(trajectory)
    path_length = 0.0
    energy = 0.0
    violations = 0
    trace: list[dict[str, Any]] = []
    status = TaskStatus.INCOMPLETE
    replans = 0
    for cycle in range(max_steps):
        if environment.distance_to_goal() <= 0.045:
            status = TaskStatus.COMPLETE
            break
        action = controller(environment, cycle)
        replans += 1
        if action is None:
            status = TaskStatus.BLOCKED
            break
        velocity, duration = _action_vector(action)
        execution = environment.execute(action)
        path_length += math.hypot(*velocity) * duration
        energy += (velocity[0] ** 2 + velocity[1] ** 2) * duration
        violations += int(execution.safety_violation)
        trace.append(
            {
                "cycle": cycle,
                "action_id": action.action_id,
                "velocity_m_s": velocity,
                "distance_m": execution.goal_distance_m,
                "status": execution.status.value,
            }
        )
        status = execution.status
        if status in {TaskStatus.COMPLETE, TaskStatus.UNSAFE}:
            break
    return ClosedLoopResult(
        controller=controller_name,
        episode_id=trajectory.episode_id,
        task_family=trajectory.task_family,
        status=status,
        steps=len(trace),
        final_distance_m=environment.distance_to_goal(),
        path_length_m=path_length,
        action_energy=energy,
        safety_violations=violations,
        replans=replans,
        trace=tuple(trace),
    )


def goal_directed_action(
    environment: PlanarControlEnvironment,
    cycle: int,
    *,
    mode: str,
    random_seed: int = 0,
) -> Action:
    position = _position(environment.state, _controlled_id(environment.task_family))
    goal = environment.goal_position
    delta = (goal[0] - position[0], goal[1] - position[1])
    distance = math.hypot(*delta)
    if mode == "random":
        rng = random.Random(random_seed + cycle)
        angle = rng.uniform(-math.pi, math.pi)
        speed = rng.uniform(0.0, environment.max_speed_m_s)
    else:
        angle = math.atan2(delta[1], delta[0])
        if mode == "reactive":
            speed = 0.6
        elif mode == "analytical":
            speed = min(environment.max_speed_m_s, distance / 0.1)
        else:
            raise ContractValidationError(f"unknown controller mode {mode!r}")
    return make_control_action(
        environment.state,
        environment.task_family,
        (speed * math.cos(angle), speed * math.sin(angle)),
        action_index=f"{mode}-{cycle}",
    )


def aggregate_closed_loop(results: Sequence[ClosedLoopResult]) -> dict[str, Any]:
    if not results:
        raise ContractValidationError("closed-loop results must not be empty")
    completed = [result for result in results if result.status is TaskStatus.COMPLETE]
    return {
        "episode_count": len(results),
        "success_rate": len(completed) / len(results),
        "mean_steps_all": sum(result.steps for result in results) / len(results),
        "mean_steps_success": (sum(result.steps for result in completed) / len(completed)) if completed else None,
        "mean_final_distance_m": sum(result.final_distance_m for result in results) / len(results),
        "mean_path_length_m": sum(result.path_length_m for result in results) / len(results),
        "mean_action_energy": sum(result.action_energy for result in results) / len(results),
        "safety_violations": sum(result.safety_violations for result in results),
        "mean_replans": sum(result.replans for result in results) / len(results),
        "by_task": {
            task: aggregate_closed_loop([result for result in results if result.task_family == task])
            for task in ("reach", "push")
            if any(result.task_family == task for result in results)
        } if len({result.task_family for result in results}) > 1 else {},
    }
