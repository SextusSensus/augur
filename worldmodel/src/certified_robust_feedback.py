"""Finite-scenario Lyapunov-certified wrench feedback proposals."""
from __future__ import annotations

import numpy as np

from .contracts import ContractValidationError
from .scenario_robust_wrench_planner import plan_scenario_robust_wrench_sequences


def _authority():
    return {
        "runtime_active": False,
        "hardware_approved": False,
        "execution_authorized": False,
    }


def certify_robust_velocity_feedback(
    sensor_world,
    scenarios,
    action_library,
    target_velocities_world,
    dt,
    maximum_force_norm,
    maximum_torque_norm,
    contraction_rate,
    practical_slack,
    confidence_sigma=3.0,
    router_policy=None,
    lyapunov_metrics=None,
):
    """Return the best common action satisfying a robust Lyapunov inequality."""
    rho = float(contraction_rate)
    epsilon = float(practical_slack)
    if not np.isfinite(rho) or not 0.0 <= rho < 1.0:
        raise ContractValidationError("feedback contraction rate differs")
    if not np.isfinite(epsilon) or epsilon < 0.0:
        raise ContractValidationError("feedback practical slack differs")

    temporal = sensor_world["observed_world"]["temporal_world"]
    bodies = temporal["bodies"]
    velocities = np.asarray([body["linear_velocity_world"] for body in bodies], float)
    targets = np.asarray(target_velocities_world, float)
    if targets.shape != velocities.shape or not np.isfinite(targets).all():
        raise ContractValidationError("feedback velocity target differs")
    body_count = len(bodies)
    if lyapunov_metrics is None:
        metrics = np.repeat(np.eye(3)[None, :, :], body_count, axis=0)
    else:
        metrics = np.asarray(lyapunov_metrics, float)
    if metrics.shape != (body_count, 3, 3) or not np.isfinite(metrics).all():
        raise ContractValidationError("feedback Lyapunov metric differs")
    for metric in metrics:
        if not np.allclose(metric, metric.T, rtol=0.0, atol=1e-12):
            raise ContractValidationError("feedback Lyapunov metric is not symmetric")
        if np.min(np.linalg.eigvalsh(metric)) < -1e-12:
            raise ContractValidationError("feedback Lyapunov metric is not positive semidefinite")
    if float(np.sum(np.trace(metrics, axis1=1, axis2=2))) <= 1e-12:
        raise ContractValidationError("feedback Lyapunov metric is zero")

    force_sets = [[] for _ in range(body_count)]
    for action in action_library:
        force = np.asarray(action.get("force_world"), float)
        if force.shape == (body_count, 3) and np.isfinite(force).all():
            for body_index in range(body_count):
                force_sets[body_index].append(force[body_index])
    for body_index, vectors in enumerate(force_sets):
        if not vectors:
            raise ContractValidationError("feedback action span is empty")
        action_matrix = np.asarray(vectors, float).T
        projector = action_matrix @ np.linalg.pinv(action_matrix)
        unsupported = (np.eye(3) - projector) @ metrics[body_index]
        if np.linalg.norm(unsupported, ord=2) > 1e-10:
            raise ContractValidationError("feedback metric exceeds action span")

    positions = np.asarray([body["pose"]["position"] for body in bodies], float)
    errors = velocities - targets
    current_v = 0.5 * float(np.einsum("bi,bij,bj->", errors, metrics, errors))

    planning = plan_scenario_robust_wrench_sequences(
        sensor_world,
        scenarios,
        action_library,
        positions,
        targets,
        dt,
        1,
        max(1, len(action_library)),
        maximum_force_norm,
        maximum_torque_norm,
        position_weight=0.0,
        velocity_weight=1.0,
        action_weight=0.0,
        contact_impulse_weight=0.0,
        terminal_weight=0.0,
        mean_risk_weight=0.0,
        confidence_sigma=confidence_sigma,
        router_policy=router_policy,
    )

    bound = rho * current_v + epsilon
    certified = []
    for candidate in planning["ranked_plans"]:
        scenario_values = {}
        for scenario_id, world in candidate["predicted_terminal_worlds"].items():
            next_velocities = np.asarray(
                [body["linear_velocity_world"] for body in world["bodies"]], float
            )
            next_errors = next_velocities - targets
            scenario_values[scenario_id] = 0.5 * float(
                np.einsum("bi,bij,bj->", next_errors, metrics, next_errors)
            )
        worst = max(scenario_values.values())
        if worst <= bound:
            certified.append(
                {
                    "action_id": candidate["action_sequence"][0],
                    "current_lyapunov": current_v,
                    "scenario_next_lyapunov": scenario_values,
                    "worst_next_lyapunov": worst,
                    "certificate_bound": bound,
                    "margin": bound - worst,
                    "predicted_next_worlds": candidate["predicted_terminal_worlds"],
                    "predicted_next_gaps": candidate["predicted_terminal_gaps"],
                    "proposal_only": True,
                    "authority": _authority(),
                }
            )
    certified.sort(key=lambda item: (item["worst_next_lyapunov"], item["action_id"]))
    selected = certified[0] if certified else None
    status = "certified_feedback_proposal" if selected else "abstained_no_certified_action"
    return {
        "schema_version": "worldmodel-certified-robust-feedback/1.0",
        "status": status,
        "selected_action": selected,
        "certified_actions": certified,
        "current_lyapunov": current_v,
        "certificate_bound": bound,
        "contraction_rate": rho,
        "practical_slack": epsilon,
        "ultimate_lyapunov_bound": epsilon / (1.0 - rho),
        "lyapunov_metrics": metrics,
        "planner_edges": planning["edges_simulated"],
        "scenario_simulations": planning["scenario_simulations"],
        "planner_status": planning["status"],
        "proposal_only": True,
        "authority": _authority(),
    }


__all__ = ["certify_robust_velocity_feedback"]
