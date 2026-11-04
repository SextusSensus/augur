"""Round 10 Gauntlet: learned-model MPC and closed-loop action proposal."""

from __future__ import annotations

import inspect
import json
import math
import sys
import traceback
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from worldmodel.src import (  # noqa: E402
    AnalyticalPlanningModel,
    CalibratedPrediction,
    CandidateDisposition,
    ContractValidationError,
    ModelPredictivePlanner,
    PlanarControlEnvironment,
    Quantity,
    TaskStatus,
    aggregate_closed_loop,
    goal_directed_action,
    load_dataset,
    load_ensemble_checkpoint,
    make_control_action,
    run_closed_loop,
)
from worldmodel.src.control import _proxy_step  # noqa: E402


CONFIG_PATH = ROOT / "configs" / "round10_mpc.json"
EVIDENCE_PATH = ROOT / "data" / "round-10-model-based-planning.json"
CONFIG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
REPLAY = load_dataset(ROOT / CONFIG["dataset_directory"])
ENSEMBLE = load_ensemble_checkpoint(
    ROOT / CONFIG["ensemble_checkpoint"],
    expected_dataset_sha256=REPLAY.manifest.record_sha256,
)
PLANNER_CONFIG = {
    key: value
    for key, value in CONFIG["planner"].items()
    if key != "max_closed_loop_steps"
}
PLANNER = ModelPredictivePlanner(ENSEMBLE, **PLANNER_CONFIG)
ANALYTICAL_MPC = ModelPredictivePlanner(AnalyticalPlanningModel(), **PLANNER_CONFIG)
TEST_RESULTS: dict[str, Any] | None = None
PLAN_LOGS: dict[str, list[Any]] = {}


@dataclass(frozen=True)
class CaseResult:
    name: str
    passed: bool
    evidence: dict[str, Any]
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "evidence": self.evidence, "error": self.error}


def _model_controller(trajectory: Any, planner: ModelPredictivePlanner, plan_log: list[Any]) -> Callable[[Any, int], Any]:
    def controller(environment: PlanarControlEnvironment, cycle: int) -> Any:
        template = trajectory.steps[min(cycle, len(trajectory.steps) - 1)]
        result = planner.plan(
            environment.state,
            environment.goal,
            environment.task_family,
            template,
            planning_cycle=cycle,
        )
        plan_log.append(result)
        return result.selected_action

    return controller


def _result_payload(result: Any, *, include_trace: bool = False) -> dict[str, Any]:
    payload = {
        "controller": result.controller,
        "episode_id": result.episode_id,
        "task_family": result.task_family,
        "status": result.status.value,
        "steps": result.steps,
        "final_distance_m": result.final_distance_m,
        "path_length_m": result.path_length_m,
        "action_energy": result.action_energy,
        "safety_violations": result.safety_violations,
        "replans": result.replans,
    }
    if include_trace:
        payload["trace"] = result.trace
    return payload


def check_candidate_generation_uses_probabilistic_model() -> dict[str, Any]:
    trajectory = REPLAY.trajectories("validation")[0]
    environment = PlanarControlEnvironment(trajectory)
    plan = PLANNER.plan(
        environment.state,
        environment.goal,
        environment.task_family,
        trajectory.steps[0],
        planning_cycle=0,
    )
    assert plan.status is TaskStatus.INCOMPLETE
    assert plan.selected_action is not None
    assert len(plan.selected_sequence) == CONFIG["planner"]["horizon"]
    assert len(plan.selected_trace) == CONFIG["planner"]["horizon"]
    assert plan.candidate_sequence_count >= CONFIG["pass_thresholds"]["minimum_candidate_sequences_examined"]
    assert all(step.disposition is CandidateDisposition.VIABLE for step in plan.selected_trace)
    assert all(step.interval_radius_m > 0 for step in plan.selected_trace)
    assert "contact_efficiency" not in inspect.getsource(ModelPredictivePlanner)
    return {
        "candidate_expansions": plan.candidate_sequence_count,
        "selected_horizon": len(plan.selected_sequence),
        "selected_score": plan.score,
        "selected_trace": [
            {
                "horizon": step.horizon,
                "velocity_m_s": step.action.parameters["velocity"].value,
                "predicted_position_m": step.predicted_position_m,
                "goal_distance_m": step.goal_distance_m,
                "interval_radius_m": step.interval_radius_m,
                "ood_score": step.ood_score,
                "disposition": step.disposition.value,
            }
            for step in plan.selected_trace
        ],
        "hidden_environment_parameter_visible_to_planner": False,
    }


def check_frozen_test_closed_loop_beats_baselines() -> dict[str, Any]:
    global TEST_RESULTS
    assert TEST_RESULTS is None
    test_trajectories = REPLAY.trajectories("test")
    model_results = []
    for trajectory in test_trajectories:
        logs: list[Any] = []
        PLAN_LOGS[trajectory.episode_id] = logs
        model_results.append(
            run_closed_loop(
                trajectory,
                "learned-mpc",
                _model_controller(trajectory, PLANNER, logs),
                max_steps=CONFIG["planner"]["max_closed_loop_steps"],
            )
        )
    baseline_results: dict[str, list[Any]] = {name: [] for name in CONFIG["baselines"]}
    for trajectory in test_trajectories:
        episode_seed = sum((index + 1) * ord(character) for index, character in enumerate(trajectory.episode_id))
        for mode in ("reactive", "analytical"):
            baseline_results[mode].append(
                run_closed_loop(
                    trajectory,
                    mode,
                    lambda environment, cycle, selected=mode: goal_directed_action(environment, cycle, mode=selected),
                    max_steps=CONFIG["planner"]["max_closed_loop_steps"],
                )
            )
        analytical_logs: list[Any] = []
        baseline_results["analytical-mpc"].append(
            run_closed_loop(
                trajectory,
                "analytical-mpc",
                _model_controller(trajectory, ANALYTICAL_MPC, analytical_logs),
                max_steps=CONFIG["planner"]["max_closed_loop_steps"],
            )
        )
        for seed_index in range(CONFIG["random_baseline_seeds_per_episode"]):
            baseline_results["random"].append(
                run_closed_loop(
                    trajectory,
                    "random",
                    lambda environment, cycle, seed=episode_seed + seed_index * 10_000: goal_directed_action(
                        environment, cycle, mode="random", random_seed=seed
                    ),
                    max_steps=CONFIG["planner"]["max_closed_loop_steps"],
                )
            )
    aggregates = {"learned-mpc": aggregate_closed_loop(model_results)}
    aggregates.update({name: aggregate_closed_loop(results) for name, results in baseline_results.items()})
    threshold = CONFIG["pass_thresholds"]
    assert aggregates["learned-mpc"]["success_rate"] >= threshold["minimum_model_success_rate"]
    for baseline in CONFIG["baselines"]:
        assert aggregates["learned-mpc"]["success_rate"] - aggregates[baseline]["success_rate"] >= threshold["minimum_success_rate_advantage"]
    assert aggregates["learned-mpc"]["safety_violations"] <= threshold["maximum_model_safety_violations"]
    assert aggregates["learned-mpc"]["by_task"]["push"]["success_rate"] == 1.0
    TEST_RESULTS = {
        "objective_order": ["success_rate", "safety_violations", "steps", "action_energy"],
        "aggregates": aggregates,
        "model_episode_results": [_result_payload(result, include_trace=True) for result in model_results],
        "baseline_episode_results": {
            name: [_result_payload(result) for result in results]
            for name, results in baseline_results.items()
        },
        "fairness": "All controllers receive identical initial states, goals, 0.1 s controls, 0.8 m/s limits, success tolerance, workspace enforcement, and maximum steps. Analytical MPC uses identical search/action candidates and differs only in transition/uncertainty prediction. Only the environment owns contact efficiency.",
    }
    return TEST_RESULTS


def check_receding_horizon_revision_and_contact_recovery() -> dict[str, Any]:
    assert TEST_RESULTS is not None
    push_results = [
        result for result in TEST_RESULTS["model_episode_results"] if result["task_family"] == "push"
    ]
    assert all(result["status"] == "complete" for result in push_results)
    recovery_evidence: dict[str, Any] = {}
    for result in push_results:
        logs = PLAN_LOGS[result["episode_id"]]
        assert len(logs) >= CONFIG["pass_thresholds"]["minimum_replans_per_successful_episode"]
        first_actions = [log.selected_action.parameters["velocity"].value for log in logs if log.selected_action is not None]
        assert len({tuple(round(value, 6) for value in action) for action in first_actions}) > 2
        reversals = sum(
            left[0] * right[0] + left[1] * right[1] < 0
            for left, right in zip(first_actions, first_actions[1:])
        )
        assert reversals > 0, "push solution never used a contact-recovery reversal"
        recovery_evidence[result["episode_id"]] = {
            "replans": len(logs),
            "distinct_first_actions": len({tuple(round(value, 6) for value in action) for action in first_actions}),
            "direction_reversals": reversals,
            "final_distance_m": result["final_distance_m"],
        }
    return {
        "interpretation": "The planner executes one action, observes hidden-dynamics outcome, and revises; reversal actions recover lost push contact.",
        "push_recovery": recovery_evidence,
    }


def check_safety_and_shift_rejection_are_independent() -> dict[str, Any]:
    safe_prediction = CalibratedPrediction(
        mean_position_m=(0.99, 0.0),
        member_positions_m=((0.99, 0.0),) * len(ENSEMBLE.members),
        raw_epistemic_std_m=0.01,
        interval_radius_m=0.05,
        ood_score=0.1,
        ood_threshold=1.0,
        shifted=False,
    )
    disposition, reason = PLANNER._classify_prediction(safe_prediction)
    assert disposition is CandidateDisposition.UNSAFE

    trajectory = REPLAY.trajectories("validation")[0]
    step = trajectory.steps[0]
    velocity = step.action.parameters["velocity"]
    assert isinstance(velocity, Quantity)
    scaled_velocity = replace(velocity, value=tuple(value * 4.0 for value in velocity.value))
    shifted_action = replace(step.action, parameters={**step.action.parameters, "velocity": scaled_velocity})
    proxy = _proxy_step(step, step.prior_state, shifted_action, suffix="shift-adversary")
    shifted_prediction = ENSEMBLE.predict(proxy)
    disposition_shift, reason_shift = PLANNER._classify_prediction(shifted_prediction)
    assert shifted_prediction.shifted and disposition_shift is CandidateDisposition.SHIFTED

    environment = PlanarControlEnvironment(trajectory)
    excessive = make_control_action(
        environment.state,
        environment.task_family,
        (1.5, 0.0),
        action_index="hardware-limit-adversary",
    )
    execution = environment.execute(excessive)
    assert execution.status is TaskStatus.UNSAFE and execution.safety_violation
    return {
        "workspace_rejection": reason,
        "shift_score": shifted_prediction.ood_score,
        "shift_threshold": shifted_prediction.ood_threshold,
        "shift_rejection": reason_shift,
        "independent_environment_speed_limit_rejection": True,
    }


def check_planning_is_deterministic_and_counterfactual() -> dict[str, Any]:
    trajectory = REPLAY.trajectories("validation")[1]
    environment = PlanarControlEnvironment(trajectory)
    first = PLANNER.plan(environment.state, environment.goal, environment.task_family, trajectory.steps[0], planning_cycle=17)
    repeated = PLANNER.plan(environment.state, environment.goal, environment.task_family, trajectory.steps[0], planning_cycle=17)
    assert first == repeated
    changed_goal_quantity = environment.goal["target_position"]
    changed_goal = {
        **environment.goal,
        "target_position": replace(changed_goal_quantity, value=(-changed_goal_quantity.value[0], -changed_goal_quantity.value[1])),
    }
    counterfactual = PLANNER.plan(environment.state, changed_goal, environment.task_family, trajectory.steps[0], planning_cycle=17)
    assert first.selected_action is not None and counterfactual.selected_action is not None
    first_velocity = first.selected_action.parameters["velocity"].value
    counterfactual_velocity = counterfactual.selected_action.parameters["velocity"].value
    assert math.dist(first_velocity, counterfactual_velocity) > 0.1
    return {
        "repeated_plan_identical": True,
        "original_goal_m": environment.goal["target_position"].value,
        "counterfactual_goal_m": changed_goal["target_position"].value,
        "original_velocity_m_s": first_velocity,
        "counterfactual_velocity_m_s": counterfactual_velocity,
    }


def check_invalid_planner_inputs_fail_closed() -> dict[str, Any]:
    rejected: dict[str, str] = {}
    for name, kwargs in (
        ("horizon_beyond_evidence", {"horizon": 7}),
        ("zero_beam", {"beam_width": 0}),
        ("negative_uncertainty_weight", {"uncertainty_weight": -1.0}),
    ):
        try:
            ModelPredictivePlanner(ENSEMBLE, **kwargs)
        except ContractValidationError as error:
            rejected[name] = str(error)
        else:
            raise AssertionError(f"{name} was accepted")
    trajectory = REPLAY.trajectories("validation")[0]
    environment = PlanarControlEnvironment(trajectory)
    try:
        make_control_action(environment.state, environment.task_family, (float("nan"), 0.0), action_index="nan")
    except ContractValidationError as error:
        rejected["nonfinite_action"] = str(error)
    else:
        raise AssertionError("non-finite action was accepted")
    return {"rejected": rejected}


def run_case(name: str, function: Callable[[], dict[str, Any]]) -> CaseResult:
    try:
        return CaseResult(name=name, passed=True, evidence=function())
    except Exception as error:
        return CaseResult(name=name, passed=False, evidence={}, error="".join(traceback.format_exception_only(type(error), error)).strip())


def main() -> int:
    checks = (
        ("candidate_generation_uses_probabilistic_model", check_candidate_generation_uses_probabilistic_model),
        ("frozen_test_closed_loop_beats_baselines", check_frozen_test_closed_loop_beats_baselines),
        ("receding_horizon_revision_recovers_contact", check_receding_horizon_revision_and_contact_recovery),
        ("safety_shift_and_environment_limits_reject", check_safety_and_shift_rejection_are_independent),
        ("planning_is_deterministic_and_counterfactual", check_planning_is_deterministic_and_counterfactual),
        ("invalid_planner_inputs_fail_closed", check_invalid_planner_inputs_fail_closed),
    )
    results = [run_case(name, function) for name, function in checks]
    report = {
        "schema_version": "1.0",
        "round": "10",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "hypothesis": "Bounded MPC through learned probabilistic dynamics improves held-out closed-loop task success while respecting shift and safety gates.",
        "checks": [result.to_dict() for result in results],
        "summary": {"passed": sum(result.passed for result in results), "total": len(results)},
        "claim_boundary": "Closed-loop learned-model planning in four held-out synthetic planar episodes; no broad task, embodiment, sim-to-real, or hardware planning claim.",
    }
    EVIDENCE_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for result in results:
        print(f"{'PASS' if result.passed else 'FAIL'} {result.name}{'' if result.error is None else ': ' + result.error}")
    print(f"ROUND_10: {report['summary']['passed']}/{report['summary']['total']} PASS")
    print(f"EVIDENCE: {EVIDENCE_PATH}")
    return 0 if all(result.passed for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
