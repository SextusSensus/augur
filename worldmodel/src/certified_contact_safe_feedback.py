"""Solver-coordinate contact barriers over robust Lyapunov feedback proposals."""
from __future__ import annotations

import numpy as np

from .certified_robust_feedback import certify_robust_velocity_feedback
from .contracts import ContractValidationError


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def certify_contact_safe_robust_feedback(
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
    contact_barrier_rate,
    confidence_sigma=3.0,
    router_policy=None,
):
    alpha = float(contact_barrier_rate)
    if not np.isfinite(alpha) or not 0.0 < alpha <= 1.0:
        raise ContractValidationError("contact barrier rate differs")
    observed = sensor_world.get("observed_world", {})
    tracks = observed.get("tracker", {}).get("tracks")
    if not isinstance(tracks, list):
        raise ContractValidationError("contact barrier tracker differs")
    live = sorted((track for track in tracks if track.get("missed_steps") == 0), key=lambda item: item.get("track_id", ""))
    ids = []
    lower = []
    for track in live:
        track_id = track.get("track_id")
        gap_mean = float(track.get("gap_mean", np.nan))
        gap_var = float(track.get("gap_var", np.nan))
        if not isinstance(track_id, str) or not track_id or track_id in ids or not np.isfinite(gap_mean) or not np.isfinite(gap_var) or gap_var < 0.0:
            raise ContractValidationError("contact barrier track differs")
        ids.append(track_id)
        lower.append(gap_mean - confidence_sigma * np.sqrt(gap_var))
    lower = np.asarray(lower, float)
    threshold = np.maximum(0.0, (1.0 - alpha) * lower)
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
    accepted = []
    if np.all(lower >= 0.0):
        for action in base["certified_actions"]:
            scenario_gaps = {
                scenario_id: np.asarray(gaps, float)
                for scenario_id, gaps in action["predicted_next_gaps"].items()
            }
            if all(gaps.shape == lower.shape and np.all(gaps >= threshold) for gaps in scenario_gaps.values()):
                item = dict(action)
                item["track_ids"] = tuple(ids)
                item["current_lower_confidence_gaps"] = lower
                item["contact_barrier_threshold"] = threshold
                item["scenario_next_gaps"] = scenario_gaps
                accepted.append(item)
    accepted.sort(key=lambda item: (item["worst_next_lyapunov"], item["action_id"]))
    selected = accepted[0] if accepted else None
    if np.any(lower < 0.0):
        status = "abstained_conservative_contact_set_violated"
    elif selected is None:
        status = "abstained_no_joint_clf_contact_barrier_action"
    else:
        status = "certified_contact_safe_feedback_proposal"
    return {
        "schema_version": "worldmodel-certified-contact-safe-feedback/1.0",
        "status": status,
        "selected_action": selected,
        "contact_safe_actions": accepted,
        "track_ids": tuple(ids),
        "current_lower_confidence_gaps": lower,
        "contact_barrier_threshold": threshold,
        "base_feedback_status": base["status"],
        "planner_status": base["planner_status"],
        "planner_edges": base["planner_edges"],
        "scenario_simulations": base["scenario_simulations"],
        "proposal_only": True,
        "authority": _authority(),
    }


__all__ = ["certify_contact_safe_robust_feedback"]
