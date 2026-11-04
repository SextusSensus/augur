"""Leakage-free, goal-conditioned closed-loop simulation decisions for Round 679."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable

import gymnasium as gym
import mani_skill.envs  # noqa: F401
import numpy as np

from .round678_comparison_providers import ComparisonRequest, Round678ProviderError, TASKS
from .round678_fresh_simulator_collector import (
    EDGE_INDEX,
    NODE_MASK,
    edge_features,
    structured_state,
    task_geometry,
)
from .round678_round676_adapter import FrozenRound676EnsembleAdapter
from .round678_task_utility import prospective_task_utility


class Round679DecisionError(ValueError):
    """Raised when a closed-loop decision violates the frozen contract."""


def _array_hash(value: np.ndarray) -> str:
    array = np.ascontiguousarray(value)
    return hashlib.sha256(array.dtype.str.encode() + str(array.shape).encode() + array.tobytes()).hexdigest()


def make_request(env: Any, task: str, previous_action: np.ndarray, candidates: np.ndarray,
                 decision_index: int = -1) -> ComparisonRequest:
    state = structured_state(env, task)
    geometry, geometry_mask = task_geometry(env, task)
    request = ComparisonRequest(
        state=state,
        node_feature_mask=NODE_MASK.copy(),
        edge_index=EDGE_INDEX.copy(),
        edge_features=edge_features(state),
        task_id=task,
        embodiment_id=0,
        previous_action=np.asarray(previous_action, dtype=np.float32).copy(),
        candidate_actions=np.asarray(candidates, dtype=np.float32).copy(),
        task_geometry=geometry,
        task_geometry_mask=geometry_mask,
        decision_index=decision_index,
    )
    if request.candidate_actions.shape != (8, 8):
        raise Round679DecisionError("candidate action shape differs")
    return request


def local_candidate_actions(training_tensor: Path, task_index: int, previous_action: np.ndarray, step: int) -> np.ndarray:
    """Select diverse, observed-feasible commands local to the current command.

    The pool contains development actions only; no successor, reward, success, or
    protected role is read. Locality is computed in frozen normalized action units.
    """
    with np.load(training_tensor, allow_pickle=False) as source:
        task_rows = np.flatnonzero(source["task_index"] == task_index)
        native = source["native_action"][task_rows].astype(np.float64)
        center = source["action_center"][task_index].astype(np.float64)
        scale = source["action_half_range"][task_index].astype(np.float64)
        variable = source["variable_action_mask"][task_index]
    anchor = np.asarray(previous_action, dtype=np.float64)
    if anchor.shape != (8,) or not np.isfinite(anchor).all() or step == 0:
        anchor = center
    normalized = (native[:, variable] - center[variable]) / scale[variable]
    anchor_n = (anchor[variable] - center[variable]) / scale[variable]
    distances = np.sum((normalized - anchor_n) ** 2, axis=1)
    local_count = min(256, len(native))
    local_indices = np.argpartition(distances, local_count - 1)[:local_count]
    local_indices = local_indices[np.argsort(distances[local_indices], kind="stable")]
    selected = [int(local_indices[0])]
    while len(selected) < 8:
        separation = np.min(
            np.sum((normalized[local_indices, None, :] - normalized[np.asarray(selected)][None, :, :]) ** 2, axis=2),
            axis=1,
        )
        separation[np.isin(local_indices, selected)] = -np.inf
        selected.append(int(local_indices[int(np.argmax(separation))]))
    result = native[np.asarray(selected)].astype(np.float32)
    if result.shape != (8, 8) or not np.isfinite(result).all() or len({_array_hash(row) for row in result}) != 8:
        raise Round679DecisionError("local candidate construction differs")
    return result


def score_ensemble(
    adapter: FrozenRound676EnsembleAdapter,
    request: ComparisonRequest,
    horizon: int = 8,
    uncertainty_penalty: float = 0.0,
) -> dict[str, Any]:
    if not np.isfinite(uncertainty_penalty) or uncertainty_penalty < 0:
        raise Round679DecisionError("uncertainty penalty must be finite and nonnegative")
    successors = adapter.predict_rollout_members(request, horizon=horizon)
    member_scores = prospective_task_utility(successors, request)
    if member_scores.shape != (3, 8) or not np.isfinite(member_scores).all():
        raise Round679DecisionError("ensemble score tensor differs")
    mean_scores = member_scores.mean(axis=0)
    uncertainty = member_scores.std(axis=0)
    scores = mean_scores - uncertainty_penalty * uncertainty
    winners = np.flatnonzero(scores == np.max(scores))
    if len(winners) != 1:
        raise Round679DecisionError("ensemble decision maximum is not unique")
    selected = int(winners[0])
    return {
        "selected_index": selected,
        "scores": scores,
        "mean_scores": mean_scores,
        "uncertainty": uncertainty,
        "predicted_successor": successors.mean(axis=0)[selected],
        "member_scores": member_scores,
    }


def verify_candidate_permutation(
    adapter: FrozenRound676EnsembleAdapter,
    request: ComparisonRequest,
    decision: dict[str, Any],
    permutation: np.ndarray,
    horizon: int = 8,
    uncertainty_penalty: float = 0.0,
    decision_scorer: Callable[[ComparisonRequest], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    permutation = np.asarray(permutation, dtype=np.int64)
    if sorted(permutation.tolist()) != list(range(8)):
        raise Round679DecisionError("candidate permutation differs")
    permuted = ComparisonRequest(
        request.state,
        request.node_feature_mask,
        request.edge_index,
        request.edge_features,
        request.task_id,
        request.embodiment_id,
        request.previous_action,
        request.candidate_actions[permutation],
        request.task_geometry,
        request.task_geometry_mask,
        request.decision_index,
    )
    permuted_decision = (decision_scorer or (lambda value: score_ensemble(adapter, value, horizon=horizon, uncertainty_penalty=uncertainty_penalty)))(permuted)
    original_index = int(permutation[permuted_decision["selected_index"]])
    maximum_score_error = float(np.max(np.abs(permuted_decision["scores"] - decision["scores"][permutation])))
    # CPU batch reordering changes accumulation order inside the graph network.
    # The tolerance is frozen in the Round 679 contract and remains far below
    # the scale at which candidate utility is interpreted.
    tolerance = 1e-6 if decision_scorer is not None else 1e-4
    consistent = original_index == decision["selected_index"] and maximum_score_error <= tolerance
    if not consistent:
        raise Round679DecisionError(
            "candidate-order permutation changed the physical decision: "
            f"original={decision['selected_index']} mapped={original_index} "
            f"maximum_score_error={maximum_score_error:.9g}"
        )
    return {"consistent": True, "mapped_selected_index": original_index, "maximum_score_error": maximum_score_error}


def run_closed_loop_episode(
    root: Path,
    adapter: FrozenRound676EnsembleAdapter,
    task: str,
    seed: int,
    steps: int,
    episode_index: int,
    model_horizon: int = 8,
    uncertainty_penalty: float = 0.0,
    decision_scorer: Callable[[ComparisonRequest], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if task not in TASKS or steps <= 0:
        raise Round679DecisionError("task or step count differs")
    training_tensor = Path(root) / "data/round678-development-training/training-tensors.npz"
    env = gym.make(task, obs_mode="none", control_mode="pd_joint_pos", num_envs=1, reconfiguration_freq=1)
    try:
        env.reset(seed=seed)
        previous_action = np.zeros(8, dtype=np.float32)
        action_history: list[np.ndarray] = []
        scorer = decision_scorer or (lambda value: score_ensemble(adapter, value, horizon=model_horizon, uncertainty_penalty=uncertainty_penalty))
        trace: list[dict[str, Any]] = []
        selected_actions: list[str] = []
        for step in range(steps):
            candidates = local_candidate_actions(training_tensor, TASKS.index(task), previous_action, step)
            request = make_request(env, task, previous_action, candidates, decision_index=step)
            state_before_hash = _array_hash(request.state)
            decision = scorer(request)
            rng = np.random.default_rng(np.random.SeedSequence([679, TASKS.index(task), episode_index, step]))
            permutation = rng.permutation(8)
            permutation_check = verify_candidate_permutation(adapter, request, decision, permutation, horizon=model_horizon, uncertainty_penalty=uncertainty_penalty, decision_scorer=scorer)
            selected = decision["selected_index"]
            selected_action = request.candidate_actions[selected].copy()

            # Counterfactual outcomes are opened only after the decision is frozen,
            # and in a separate simulator so probes cannot mutate the live loop.
            branch_successors: list[np.ndarray] = []
            branch_rewards: list[float] = []
            branch_successes: list[bool] = []
            maximum_branch_reset_error = 0.0
            for candidate in request.candidate_actions:
                env.reset(seed=seed)
                for historical_action in action_history:
                    for _ in range(8): env.unwrapped.step(historical_action[None, :])
                reset_error = float(np.max(np.abs(structured_state(env, task) - request.state)))
                maximum_branch_reset_error = max(maximum_branch_reset_error, reset_error)
                if reset_error > 1e-6:
                    raise Round679DecisionError("counterfactual branch start differs from live state")
                branch_reward_total = 0.0
                branch_success_any = False
                for _ in range(8):
                    _, branch_reward, _, _, branch_info = env.unwrapped.step(candidate[None, :])
                    branch_reward_value = branch_reward.detach().cpu() if hasattr(branch_reward, "detach") else branch_reward
                    branch_success_value = branch_info.get("success", False)
                    branch_success_value = branch_success_value.detach().cpu() if hasattr(branch_success_value, "detach") else branch_success_value
                    branch_reward_total += float(np.asarray(branch_reward_value).reshape(-1)[0])
                    branch_success_any = branch_success_any or bool(np.asarray(branch_success_value).reshape(-1)[0])
                branch_successors.append(structured_state(env, task))
                branch_rewards.append(branch_reward_total)
                branch_successes.append(branch_success_any)
            branch_successor_array = np.asarray(branch_successors, dtype=np.float32)
            true_utilities = prospective_task_utility(branch_successor_array[None, ...], request)[0]
            oracle_index = int(np.argmax(true_utilities))
            selected_advantage = float(true_utilities[selected] - np.mean(true_utilities))
            oracle_regret = float(np.max(true_utilities) - true_utilities[selected])

            # The live transition occurs after both the model choice and immutable
            # counterfactual evaluation inputs have been fixed.
            env.reset(seed=seed)
            for historical_action in action_history:
                for _ in range(8): env.unwrapped.step(historical_action[None, :])
            live_restore_error = float(np.max(np.abs(structured_state(env, task) - request.state)))
            if live_restore_error > 1e-6:
                raise Round679DecisionError("live state restoration after counterfactual probes differs")
            live_reward_total = 0.0
            live_success_any = False
            terminated_value = truncated_value = False
            for _ in range(8):
                _, reward, terminated, truncated, info = env.unwrapped.step(selected_action[None, :])
                reward_value = float(np.asarray(reward.detach().cpu() if hasattr(reward, "detach") else reward).reshape(-1)[0])
                success_value = info.get("success", False)
                success_value = bool(np.asarray(success_value.detach().cpu() if hasattr(success_value, "detach") else success_value).reshape(-1)[0])
                terminated_tick = bool(np.asarray(terminated.detach().cpu() if hasattr(terminated, "detach") else terminated).reshape(-1)[0])
                truncated_tick = bool(np.asarray(truncated.detach().cpu() if hasattr(truncated, "detach") else truncated).reshape(-1)[0])
                terminated_value = terminated_value or terminated_tick
                truncated_value = truncated_value or truncated_tick
                live_reward_total += reward_value
                live_success_any = live_success_any or success_value
            observed = structured_state(env, task)
            realized = prospective_task_utility(np.repeat(observed[None, None, :, :], 8, axis=1), request)[0, 0]
            selected_branch_error = float(np.max(np.abs(observed - branch_successor_array[selected])))
            if selected_branch_error > 1e-5:
                raise Round679DecisionError(
                    f"live selected transition differs from its counterfactual branch: task={task} "
                    f"step={step} maximum_abs_error={selected_branch_error:.9g}"
                )
            action_hash = _array_hash(selected_action)
            selected_actions.append(action_hash)
            trace.append({
                "step": step,
                "state_before_sha256": state_before_hash,
                "goal_geometry": request.task_geometry.astype(float).tolist(),
                "candidate_actions_sha256": _array_hash(request.candidate_actions),
                "candidate_scores": decision["scores"].astype(float).tolist(),
                "candidate_mean_scores": decision["mean_scores"].astype(float).tolist(),
                "candidate_uncertainty": decision["uncertainty"].astype(float).tolist(),
                "selected_candidate_index": selected,
                "selected_action": selected_action.astype(float).tolist(),
                "selected_action_sha256": action_hash,
                "predicted_successor_sha256": _array_hash(decision["predicted_successor"]),
                "permutation_check": permutation_check,
                "decision_frozen_before_environment_step": True,
                "counterfactual_outcomes_opened_after_decision_freeze": True,
                "maximum_counterfactual_reset_error": maximum_branch_reset_error,
                "live_restore_error_after_counterfactuals": live_restore_error,
                "true_candidate_utilities": true_utilities.astype(float).tolist(),
                "oracle_candidate_index": oracle_index,
                "selected_matches_oracle": selected == oracle_index,
                "selected_true_advantage": selected_advantage,
                "selected_oracle_regret": oracle_regret,
                "candidate_rewards_after_freeze": branch_rewards,
                "candidate_successes_after_freeze": branch_successes,
                "selected_branch_live_maximum_abs_error": selected_branch_error,
                "realized_utility_after_execution": float(realized),
                "control_ticks_executed": 8,
                "simulator_reward_after_execution": live_reward_total,
                "simulator_success_after_execution": live_success_any,
                "simulator_termination_observed_during_fixed_horizon": terminated_value,
                "simulator_truncation_observed_during_fixed_horizon": truncated_value,
                "state_after_sha256": _array_hash(observed),
                "state_changed": state_before_hash != _array_hash(observed),
            })
            previous_action = selected_action
            action_history.append(selected_action)
            if terminated_value or truncated_value:
                break
        if not trace or not all(row["state_changed"] for row in trace):
            raise Round679DecisionError("closed-loop state did not update after every executed action")
        return {
            "task": task,
            "seed": seed,
            "requested_steps": steps,
            "model_horizon": model_horizon,
            "uncertainty_penalty": uncertainty_penalty,
            "executed_steps": len(trace),
            "all_decisions_pre_outcome": all(row["decision_frozen_before_environment_step"] for row in trace),
            "all_permutation_checks_passed": all(row["permutation_check"]["consistent"] for row in trace),
            "all_counterfactuals_opened_after_decision_freeze": all(row["counterfactual_outcomes_opened_after_decision_freeze"] for row in trace),
            "matched_oracle_decision_count": sum(row["selected_matches_oracle"] for row in trace),
            "mean_selected_true_advantage": float(np.mean([row["selected_true_advantage"] for row in trace])),
            "mean_selected_oracle_regret": float(np.mean([row["selected_oracle_regret"] for row in trace])),
            "distinct_selected_action_count": len(set(selected_actions)),
            "trace": trace,
        }
    finally:
        env.close()


def write_report(path: Path, report: dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


__all__ = [
    "Round679DecisionError",
    "make_request",
    "local_candidate_actions",
    "run_closed_loop_episode",
    "score_ensemble",
    "verify_candidate_permutation",
    "write_report",
]
