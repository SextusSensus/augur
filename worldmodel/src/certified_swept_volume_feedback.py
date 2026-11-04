"""Robust Lyapunov feedback filtered by uncertain spherical swept volumes."""
from __future__ import annotations

import numpy as np

from .certified_robust_feedback import certify_robust_velocity_feedback
from .contracts import ContractValidationError


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def segment_minimum_distance(relative_start, relative_end):
    start = np.asarray(relative_start, float)
    end = np.asarray(relative_end, float)
    delta = end - start
    denominator = float(delta @ delta)
    tau = 0.0 if denominator <= 1e-30 else float(np.clip(-(start @ delta) / denominator, 0.0, 1.0))
    closest = start + tau * delta
    return float(np.linalg.norm(closest)), tau, closest


def certify_swept_volume_robust_feedback(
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
    confidence_sigma=3.0,
    router_policy=None,
):
    temporal = sensor_world.get("observed_world", {}).get("temporal_world", {})
    bodies = temporal.get("bodies")
    if not isinstance(bodies, list) or not bodies:
        raise ContractValidationError("swept-volume body world differs")
    body_count = len(bodies)
    radii = np.asarray(body_radii, float)
    margin = float(safety_margin)
    sigma = float(confidence_sigma)
    if radii.shape != (body_count,) or not np.isfinite(radii).all() or np.any(radii < 0.0) or not np.isfinite(margin) or margin < 0.0 or not np.isfinite(sigma) or sigma < 0.0:
        raise ContractValidationError("swept-volume safety geometry differs")
    if not isinstance(obstacle_beliefs, list):
        raise ContractValidationError("swept-volume obstacle population differs")
    obstacles = []
    seen = set()
    for obstacle in obstacle_beliefs:
        obstacle_id = obstacle.get("obstacle_id")
        body_index = obstacle.get("body_index")
        center = np.asarray(obstacle.get("center_world"), float)
        velocity = np.asarray(obstacle.get("velocity_world"), float)
        center_cov = np.asarray(obstacle.get("center_covariance"), float)
        velocity_cov = np.asarray(obstacle.get("velocity_covariance"), float)
        radius = float(obstacle.get("radius_mean", np.nan))
        radius_std = float(obstacle.get("radius_std", np.nan))
        if not isinstance(obstacle_id, str) or not obstacle_id or obstacle_id in seen or not isinstance(body_index, int) or isinstance(body_index, bool) or not 0 <= body_index < body_count:
            raise ContractValidationError("swept-volume obstacle identity differs")
        seen.add(obstacle_id)
        if center.shape != (3,) or velocity.shape != (3,) or center_cov.shape != (3, 3) or velocity_cov.shape != (3, 3) or not np.isfinite(center).all() or not np.isfinite(velocity).all() or not np.isfinite(center_cov).all() or not np.isfinite(velocity_cov).all() or not np.isfinite(radius) or radius < 0.0 or not np.isfinite(radius_std) or radius_std < 0.0:
            raise ContractValidationError("swept-volume obstacle geometry differs")
        for covariance in (center_cov, velocity_cov):
            if not np.allclose(covariance, covariance.T, rtol=0.0, atol=1e-12) or np.min(np.linalg.eigvalsh(covariance)) < -1e-12:
                raise ContractValidationError("swept-volume covariance differs")
        inflation = sigma * (np.sqrt(max(0.0, float(np.max(np.linalg.eigvalsh(center_cov))))) + dt * np.sqrt(max(0.0, float(np.max(np.linalg.eigvalsh(velocity_cov))))) + radius_std)
        obstacles.append({"obstacle_id": obstacle_id, "body_index": body_index, "center": center, "next_center": center + dt * velocity, "required_distance": float(radii[body_index] + radius + margin + inflation), "uncertainty_inflation": float(inflation)})
    obstacles.sort(key=lambda item: item["obstacle_id"])
    starts = np.asarray([body["pose"]["position"] for body in bodies], float)
    initial_clearances = [float(np.linalg.norm(starts[item["body_index"]] - item["center"]) - item["required_distance"]) for item in obstacles]
    base = certify_robust_velocity_feedback(sensor_world, scenarios, action_library, target_velocities_world, dt, maximum_force_norm, maximum_torque_norm, contraction_rate, practical_slack, confidence_sigma=confidence_sigma, router_policy=router_policy, lyapunov_metrics=lyapunov_metrics)
    accepted = []
    if all(clearance >= 0.0 for clearance in initial_clearances):
        for action in base["certified_actions"]:
            certificates = {}
            valid = True
            for scenario_id, world in action["predicted_next_worlds"].items():
                ends = np.asarray([body["pose"]["position"] for body in world["bodies"]], float)
                records = []
                for item in obstacles:
                    distance, tau, closest = segment_minimum_distance(starts[item["body_index"]] - item["center"], ends[item["body_index"]] - item["next_center"])
                    clearance = distance - item["required_distance"]
                    records.append({"obstacle_id": item["obstacle_id"], "minimum_distance": distance, "required_distance": item["required_distance"], "minimum_clearance": clearance, "minimizer_tau": tau, "closest_relative_vector": closest})
                    if clearance < 0.0:
                        valid = False
                certificates[scenario_id] = records
            if valid:
                item = dict(action)
                item["swept_volume_certificates"] = certificates
                accepted.append(item)
    accepted.sort(key=lambda item: (item["worst_next_lyapunov"], item["action_id"]))
    selected = accepted[0] if accepted else None
    if any(clearance < 0.0 for clearance in initial_clearances):
        status = "abstained_initial_swept_volume_unsafe"
    elif selected is None:
        status = "abstained_no_joint_clf_swept_volume_action"
    else:
        status = "certified_swept_volume_feedback_proposal"
    return {"schema_version": "worldmodel-certified-swept-volume-feedback/1.0", "status": status, "selected_action": selected, "safe_actions": accepted, "base_selected_action_id": None if base["selected_action"] is None else base["selected_action"]["action_id"], "obstacle_ids": tuple(item["obstacle_id"] for item in obstacles), "initial_clearances": np.asarray(initial_clearances), "planner_status": base["planner_status"], "planner_edges": base["planner_edges"], "scenario_simulations": base["scenario_simulations"], "proposal_only": True, "authority": _authority()}


__all__ = ["segment_minimum_distance", "certify_swept_volume_robust_feedback"]
