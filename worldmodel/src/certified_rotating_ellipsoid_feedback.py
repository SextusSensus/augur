"""Conservative time-sliced sweeps for rotating ellipsoid beliefs."""
from __future__ import annotations

import numpy as np

from .certified_ellipsoid_swept_feedback import segment_minimum_ellipsoid_quadratic
from .certified_robust_feedback import certify_robust_velocity_feedback
from .contracts import ContractValidationError


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def _skew(vector):
    return np.array(
        [[0.0, -vector[2], vector[1]], [vector[2], 0.0, -vector[0]], [-vector[1], vector[0], 0.0]]
    )


def rotation_exponential(rotation_vector):
    vector = np.asarray(rotation_vector, dtype=float)
    theta = float(np.linalg.norm(vector))
    if theta <= 1e-14:
        skew = _skew(vector)
        return np.eye(3) + skew + 0.5 * skew @ skew
    axis = vector / theta
    skew = _skew(axis)
    return np.eye(3) + np.sin(theta) * skew + (1 - np.cos(theta)) * (skew @ skew)


def _abstention(base, obstacles, initial, time_slices, status):
    return {
        "schema_version": "worldmodel-certified-rotating-ellipsoid-feedback/1.0",
        "status": status,
        "selected_action": None,
        "safe_actions": [],
        "base_selected_action_id": None if base["selected_action"] is None else base["selected_action"]["action_id"],
        "base_certified_action_count": len(base["certified_actions"]),
        "obstacle_ids": tuple(item["obstacle_id"] for item in obstacles),
        "initial_quadratic_margins": np.asarray(initial),
        "time_slices": time_slices,
        "slice_evaluations": 0,
        "planner_status": base["planner_status"],
        "planner_edges": base["planner_edges"],
        "scenario_simulations": base["scenario_simulations"],
        "proposal_only": True,
        "authority": _authority(),
    }


def certify_rotating_ellipsoid_robust_feedback(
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
    body_radii,
    obstacle_beliefs,
    safety_margin,
    time_slices,
    confidence_sigma=3.0,
    router_policy=None,
):
    bodies = sensor_world.get("observed_world", {}).get("temporal_world", {}).get("bodies")
    body_count = 0 if not isinstance(bodies, list) else len(bodies)
    radii = np.asarray(body_radii, dtype=float)
    margin = float(safety_margin)
    sigma = float(confidence_sigma)
    if (
        body_count <= 0
        or not isinstance(time_slices, int)
        or isinstance(time_slices, bool)
        or time_slices <= 0
        or radii.shape != (body_count,)
        or not np.isfinite(radii).all()
        or np.any(radii < 0)
        or not np.isfinite(margin)
        or margin < 0
        or not np.isfinite(sigma)
        or sigma < 0
        or not isinstance(obstacle_beliefs, list)
    ):
        raise ContractValidationError("rotating ellipsoid population differs")

    obstacles = []
    seen = set()
    missing_mismatch_bound = False
    for belief in obstacle_beliefs:
        obstacle_id = belief.get("obstacle_id")
        body_index = belief.get("body_index")
        center = np.asarray(belief.get("center_world"), dtype=float)
        velocity = np.asarray(belief.get("velocity_world"), dtype=float)
        center_covariance = np.asarray(belief.get("center_covariance"), dtype=float)
        velocity_covariance = np.asarray(belief.get("velocity_covariance"), dtype=float)
        orientation = np.asarray(belief.get("orientation_world"), dtype=float)
        axes = np.asarray(belief.get("semi_axes_mean"), dtype=float)
        axis_std = np.asarray(belief.get("semi_axes_std"), dtype=float)
        omega = np.asarray(belief.get("angular_velocity_world"), dtype=float)
        omega_covariance = np.asarray(belief.get("angular_velocity_covariance"), dtype=float)
        alpha = np.asarray(belief.get("angular_acceleration_world", np.zeros(3)), dtype=float)
        alpha_covariance = np.asarray(
            belief.get("angular_acceleration_covariance", np.zeros((3, 3))), dtype=float
        )
        has_jerk_bound = "angular_jerk_bound" in belief
        jerk_bound = float(belief.get("angular_jerk_bound", 0.0))
        mismatch_active = belief.get("mismatch_active", False)
        arrays = (
            center,
            velocity,
            center_covariance,
            velocity_covariance,
            orientation,
            axes,
            axis_std,
            omega,
            omega_covariance,
            alpha,
            alpha_covariance,
        )
        if (
            not isinstance(obstacle_id, str)
            or not obstacle_id
            or obstacle_id in seen
            or not isinstance(body_index, int)
            or isinstance(body_index, bool)
            or not 0 <= body_index < body_count
            or center.shape != (3,)
            or velocity.shape != (3,)
            or center_covariance.shape != (3, 3)
            or velocity_covariance.shape != (3, 3)
            or orientation.shape != (3, 3)
            or axes.shape != (3,)
            or axis_std.shape != (3,)
            or omega.shape != (3,)
            or omega_covariance.shape != (3, 3)
            or alpha.shape != (3,)
            or alpha_covariance.shape != (3, 3)
            or not all(np.isfinite(value).all() for value in arrays)
            or np.any(axes <= 0)
            or np.any(axis_std < 0)
            or not np.isfinite(jerk_bound)
            or jerk_bound < 0
            or not isinstance(mismatch_active, (bool, np.bool_))
        ):
            raise ContractValidationError("rotating ellipsoid obstacle differs")
        if not np.allclose(orientation.T @ orientation, np.eye(3), rtol=0, atol=1e-10) or abs(
            np.linalg.det(orientation) - 1
        ) > 1e-10:
            raise ContractValidationError("rotating ellipsoid orientation differs")
        for covariance in (
            center_covariance,
            velocity_covariance,
            omega_covariance,
            alpha_covariance,
        ):
            if not np.allclose(covariance, covariance.T, rtol=0, atol=1e-12) or np.min(
                np.linalg.eigvalsh(covariance)
            ) < -1e-12:
                raise ContractValidationError("rotating ellipsoid covariance differs")
        seen.add(obstacle_id)
        missing_mismatch_bound = missing_mismatch_bound or (bool(mismatch_active) and not has_jerk_bound)
        base_inflation = sigma * (
            np.sqrt(max(0.0, float(np.max(np.linalg.eigvalsh(center_covariance)))))
            + dt * np.sqrt(max(0.0, float(np.max(np.linalg.eigvalsh(velocity_covariance)))))
            + float(np.max(axis_std))
        )
        obstacles.append(
            {
                "obstacle_id": obstacle_id,
                "body_index": body_index,
                "center": center,
                "velocity": velocity,
                "orientation": orientation,
                "axes": axes,
                "omega": omega,
                "alpha": alpha,
                "omega_std": np.sqrt(max(0.0, float(np.max(np.linalg.eigvalsh(omega_covariance))))),
                "alpha_std": np.sqrt(max(0.0, float(np.max(np.linalg.eigvalsh(alpha_covariance))))),
                "jerk_bound": jerk_bound,
                "bounded_jerk_enabled": has_jerk_bound,
                "base_inflation": base_inflation,
            }
        )
    obstacles.sort(key=lambda item: item["obstacle_id"])

    starts = np.asarray([body["pose"]["position"] for body in bodies])
    initial = []
    for obstacle in obstacles:
        expanded = (
            obstacle["axes"]
            + radii[obstacle["body_index"]]
            + margin
            + obstacle["base_inflation"]
        )
        metric = obstacle["orientation"] @ np.diag(1 / (expanded * expanded)) @ obstacle["orientation"].T
        relative = starts[obstacle["body_index"]] - obstacle["center"]
        initial.append(float(relative @ metric @ relative - 1))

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
    if missing_mismatch_bound:
        return _abstention(
            base,
            obstacles,
            initial,
            time_slices,
            "abstained_missing_angular_jerk_bound_during_mismatch",
        )

    accepted = []
    evaluations = 0
    slice_dt = dt / time_slices
    if all(value >= 0 for value in initial):
        for action in base["certified_actions"]:
            certificates = {}
            valid = True
            for scenario_id, world in action["predicted_next_worlds"].items():
                ends = np.asarray([body["pose"]["position"] for body in world["bodies"]])
                rows = []
                for obstacle in obstacles:
                    for index in range(time_slices):
                        evaluations += 1
                        u0 = index / time_slices
                        u1 = (index + 1) / time_slices
                        midpoint = 0.5 * (u0 + u1)
                        midpoint_time = midpoint * dt
                        body_start = (1 - u0) * starts[obstacle["body_index"]] + u0 * ends[obstacle["body_index"]]
                        body_end = (1 - u1) * starts[obstacle["body_index"]] + u1 * ends[obstacle["body_index"]]
                        obstacle_start = obstacle["center"] + u0 * dt * obstacle["velocity"]
                        obstacle_end = obstacle["center"] + u1 * dt * obstacle["velocity"]
                        midpoint_orientation = rotation_exponential(
                            obstacle["omega"] * midpoint_time
                            + 0.5 * obstacle["alpha"] * midpoint_time * midpoint_time
                        ) @ obstacle["orientation"]
                        speed_bound = float(
                            np.linalg.norm(obstacle["omega"] + obstacle["alpha"] * midpoint_time)
                            + sigma * (obstacle["omega_std"] + dt * obstacle["alpha_std"])
                            + np.linalg.norm(obstacle["alpha"]) * slice_dt / 2
                        )
                        local_angle = min(np.pi, speed_bound * slice_dt / 2)
                        local_inflation = 2 * float(np.max(obstacle["axes"])) * np.sin(local_angle / 2)
                        reachable_angle = 0.0
                        if obstacle["bounded_jerk_enabled"]:
                            reachable_angle = min(
                                np.pi,
                                sigma
                                * (
                                    obstacle["omega_std"] * midpoint_time
                                    + 0.5 * obstacle["alpha_std"] * midpoint_time**2
                                )
                                + obstacle["jerk_bound"] * midpoint_time**3 / 6,
                            )
                        reachable_inflation = 2 * float(np.max(obstacle["axes"])) * np.sin(
                            reachable_angle / 2
                        )
                        total_rotation_inflation = local_inflation + reachable_inflation
                        expanded = (
                            obstacle["axes"]
                            + radii[obstacle["body_index"]]
                            + margin
                            + obstacle["base_inflation"]
                            + total_rotation_inflation
                        )
                        metric = midpoint_orientation @ np.diag(1 / (expanded * expanded)) @ midpoint_orientation.T
                        value, tau, closest = segment_minimum_ellipsoid_quadratic(
                            body_start - obstacle_start,
                            body_end - obstacle_end,
                            metric,
                        )
                        rows.append(
                            {
                                "obstacle_id": obstacle["obstacle_id"],
                                "slice_index": index,
                                "minimum_quadratic": value,
                                "quadratic_margin": value - 1.0,
                                "minimizer_tau": tau,
                                "closest_relative_vector": closest,
                                "rotational_inflation": total_rotation_inflation,
                                "local_rotational_inflation": local_inflation,
                                "reachable_angle_bound": reachable_angle,
                                "reachable_rotational_inflation": reachable_inflation,
                                "midpoint_orientation": midpoint_orientation,
                                "expanded_axes": expanded,
                            }
                        )
                        valid = valid and value >= 1.0
                certificates[scenario_id] = rows
            if valid:
                item = dict(action)
                item["rotating_ellipsoid_certificates"] = certificates
                accepted.append(item)

    accepted.sort(key=lambda item: (item["worst_next_lyapunov"], item["action_id"]))
    selected = None if not accepted else accepted[0]
    status = (
        "abstained_initial_rotating_ellipsoid_unsafe"
        if any(value < 0 for value in initial)
        else (
            "abstained_no_joint_clf_rotating_ellipsoid_action"
            if selected is None
            else "certified_rotating_ellipsoid_feedback_proposal"
        )
    )
    return {
        "schema_version": "worldmodel-certified-rotating-ellipsoid-feedback/1.0",
        "status": status,
        "selected_action": selected,
        "safe_actions": accepted,
        "base_selected_action_id": None if base["selected_action"] is None else base["selected_action"]["action_id"],
        "base_certified_action_count": len(base["certified_actions"]),
        "obstacle_ids": tuple(item["obstacle_id"] for item in obstacles),
        "initial_quadratic_margins": np.asarray(initial),
        "time_slices": time_slices,
        "slice_evaluations": evaluations,
        "planner_status": base["planner_status"],
        "planner_edges": base["planner_edges"],
        "scenario_simulations": base["scenario_simulations"],
        "proposal_only": True,
        "authority": _authority(),
    }


__all__ = ["rotation_exponential", "certify_rotating_ellipsoid_robust_feedback"]
