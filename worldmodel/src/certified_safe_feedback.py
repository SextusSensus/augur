"""Joint finite-scenario control-Lyapunov/control-barrier proposals."""
from __future__ import annotations

import numpy as np

from .certified_robust_feedback import certify_robust_velocity_feedback
from .contracts import ContractValidationError


def _authority():
    return {
        "runtime_active": False,
        "hardware_approved": False,
        "execution_authorized": False,
    }


def certify_safe_robust_velocity_feedback(
    sensor_world,
    scenarios,
    action_library,
    target_velocities_world,
    dt,
    maximum_force_norm,
    maximum_torque_norm,
    contraction_rate,
    practical_slack,
    lyapunov_metrics,
    barrier_matrix,
    barrier_bound,
    barrier_rate,
    confidence_sigma=3.0,
    router_policy=None,
):
    alpha = float(barrier_rate)
    if not np.isfinite(alpha) or not 0.0 < alpha <= 1.0:
        raise ContractValidationError("feedback barrier rate differs")
    temporal = sensor_world["observed_world"]["temporal_world"]
    positions = np.asarray(
        [body["pose"]["position"] for body in temporal["bodies"]], float
    ).reshape(-1)
    matrix = np.asarray(barrier_matrix, float)
    bound = np.asarray(barrier_bound, float)
    if (
        matrix.ndim != 2
        or matrix.shape[1] != positions.size
        or matrix.shape[0] == 0
        or bound.shape != (matrix.shape[0],)
        or not np.isfinite(matrix).all()
        or not np.isfinite(bound).all()
        or np.any(np.linalg.norm(matrix, axis=1) <= 1e-12)
    ):
        raise ContractValidationError("feedback barrier geometry differs")

    current_values = bound - matrix @ positions
    base = certify_robust_velocity_feedback(
        sensor_world,
        scenarios,
        action_library,
        target_velocities_world,
        dt,
        maximum_force_norm,
        maximum_torque_norm,
        contraction_rate,
        practical_slack,
        confidence_sigma=confidence_sigma,
        router_policy=router_policy,
        lyapunov_metrics=lyapunov_metrics,
    )
    threshold = (1.0 - alpha) * current_values
    safe_actions = []
    if np.all(current_values >= 0.0):
        for action in base["certified_actions"]:
            scenario_values = {}
            valid = True
            for scenario_id, world in action["predicted_next_worlds"].items():
                next_positions = np.asarray(
                    [body["pose"]["position"] for body in world["bodies"]], float
                ).reshape(-1)
                values = bound - matrix @ next_positions
                scenario_values[scenario_id] = values
                if np.any(values < threshold):
                    valid = False
            if valid:
                item = dict(action)
                item["scenario_next_barrier_values"] = scenario_values
                item["current_barrier_values"] = current_values
                item["barrier_threshold"] = threshold
                safe_actions.append(item)
    safe_actions.sort(key=lambda item: (item["worst_next_lyapunov"], item["action_id"]))
    selected = safe_actions[0] if safe_actions else None
    if np.any(current_values < 0.0):
        status = "abstained_initial_state_outside_safe_set"
    elif selected is None:
        status = "abstained_no_joint_clf_cbf_action"
    else:
        status = "certified_safe_feedback_proposal"
    return {
        "schema_version": "worldmodel-certified-safe-feedback/1.0",
        "status": status,
        "selected_action": selected,
        "safe_certified_actions": safe_actions,
        "base_feedback_status": base["status"],
        "base_selected_action_id": None
        if base["selected_action"] is None
        else base["selected_action"]["action_id"],
        "current_barrier_values": current_values,
        "barrier_threshold": threshold,
        "barrier_rate": alpha,
        "planner_edges": base["planner_edges"],
        "scenario_simulations": base["scenario_simulations"],
        "planner_status": base["planner_status"],
        "proposal_only": True,
        "authority": _authority(),
    }


__all__ = ["certify_safe_robust_velocity_feedback"]
