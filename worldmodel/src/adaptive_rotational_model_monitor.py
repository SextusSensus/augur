"""Adaptive SO(3) motion-model selection and conservative mismatch monitoring."""
from __future__ import annotations

import numpy as np

from .certified_rotating_ellipsoid_feedback import rotation_exponential
from .contracts import ContractValidationError
from .extent_angular_acceleration_estimator import (
    initialize_extent_angular_acceleration_estimator,
    update_extent_angular_acceleration_estimator,
)
from .extent_rotation_state_estimator import _so3_log


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def initialize_adaptive_rotational_model_monitor():
    return {
        "schema_version": "worldmodel-adaptive-rotational-model-monitor/1.0",
        "time": 0.0,
        "acceleration_estimator": initialize_extent_angular_acceleration_estimator(),
        "model_states": {},
        "retired_track_ids": [],
        "authority": _authority(),
    }


def _angle(left, right):
    return float(np.linalg.norm(_so3_log(left @ right.T)))


def update_adaptive_rotational_model_monitor(
    previous,
    timestamp,
    extent_beliefs,
    *,
    mismatch_sigma=4.0,
    absolute_residual_floor=0.01,
    recovery_dwell_steps=3,
    model_dwell_steps=2,
    static_rate_tolerance=1e-6,
    acceleration_tolerance=1e-5,
    mismatch_process_std=2.0,
    **estimator_policy,
):
    if previous.get("schema_version") != "worldmodel-adaptive-rotational-model-monitor/1.0":
        raise ContractValidationError("adaptive rotational population differs")
    time = float(timestamp)
    dt = time - float(previous["time"])
    scalars = [mismatch_sigma, absolute_residual_floor, static_rate_tolerance, acceleration_tolerance, mismatch_process_std]
    if (
        not np.isfinite(time)
        or dt <= 0
        or any(not np.isfinite(float(x)) or float(x) < 0 for x in scalars)
        or not isinstance(recovery_dwell_steps, int)
        or isinstance(recovery_dwell_steps, bool)
        or recovery_dwell_steps < 1
        or not isinstance(model_dwell_steps, int)
        or isinstance(model_dwell_steps, bool)
        or model_dwell_steps < 1
    ):
        raise ContractValidationError("adaptive rotational policy differs")

    acceleration = update_extent_angular_acceleration_estimator(
        previous["acceleration_estimator"], time, extent_beliefs, **estimator_policy
    )
    outputs = {}
    for obstacle_id, current in acceleration["acceleration_states"].items():
        old = previous["model_states"].get(obstacle_id)
        orientation = np.asarray(current["orientation_world"], dtype=float)
        omega = np.asarray(current["angular_velocity_world"], dtype=float)
        alpha = np.asarray(current["angular_acceleration_world"], dtype=float)
        missed = int(current["missed_steps"])
        residuals = {"constant_orientation": None, "constant_velocity": None, "constant_acceleration": None}
        normalized = None

        if old is not None:
            old_orientation = np.asarray(old["orientation_world"], dtype=float)
            old_omega = np.asarray(old["angular_velocity_world"], dtype=float)
            old_alpha = np.asarray(old["angular_acceleration_world"], dtype=float)
            predictions = {
                "constant_orientation": old_orientation,
                "constant_velocity": rotation_exponential(old_omega * dt) @ old_orientation,
                "constant_acceleration": rotation_exponential(old_omega * dt + 0.5 * old_alpha * dt * dt) @ old_orientation,
            }
            residuals = {name: _angle(orientation, prediction) for name, prediction in predictions.items()}
            omega_cov = np.asarray(old["angular_velocity_covariance"], dtype=float)
            alpha_cov = np.asarray(old["angular_acceleration_covariance"], dtype=float)
            variance = max(
                1e-12,
                dt * dt * float(np.max(np.linalg.eigvalsh(omega_cov)))
                + 0.25 * dt**4 * float(np.max(np.linalg.eigvalsh(alpha_cov))),
            )
            normalized = residuals["constant_acceleration"] / np.sqrt(variance)
        else:
            variance = max(1e-12, dt * dt * float(np.max(np.linalg.eigvalsh(current["angular_velocity_covariance"]))))

        identifiable = current["status"] != "rotation_unidentifiable"
        enough_acceleration = current["status"] == "estimated_angular_acceleration"
        if not identifiable:
            candidate = "unidentifiable"
        elif np.linalg.norm(omega) <= static_rate_tolerance and np.linalg.norm(alpha) <= acceleration_tolerance:
            candidate = "constant_orientation"
        elif enough_acceleration and np.linalg.norm(alpha) > acceleration_tolerance:
            candidate = "constant_acceleration"
        else:
            candidate = "constant_velocity"

        previous_mismatch = bool(old and old["mismatch_active"])
        innovation_outlier = bool(
            old is not None
            and int(old.get("orientation_observations", 0)) >= 2
            and missed == 0
            and residuals["constant_acceleration"] > absolute_residual_floor
            and normalized > mismatch_sigma
        )
        if missed > 0:
            mismatch = previous_mismatch
            recovery_streak = 0
            status = "predicted_model_during_occlusion"
        elif innovation_outlier:
            mismatch = True
            recovery_streak = 0
            status = "rotational_model_mismatch"
        elif previous_mismatch:
            recovery_streak = int(old["recovery_inlier_streak"]) + 1
            mismatch = recovery_streak < recovery_dwell_steps
            status = "rotational_model_mismatch_recovering" if mismatch else "rotational_model_recovered"
        else:
            mismatch = False
            recovery_streak = 0
            status = "rotational_model_selected"

        old_candidate = None if old is None else old["candidate_model"]
        candidate_streak = 1 if candidate != old_candidate else int(old["candidate_model_streak"]) + 1
        selected = "constant_orientation" if old is None else old["selected_model"]
        if candidate in ("unidentifiable",) or candidate_streak >= model_dwell_steps:
            selected = candidate
        if mismatch:
            selected = "model_mismatch"

        nominal_radius = mismatch_sigma * np.sqrt(variance)
        previous_inflation = 0.0 if old is None else float(old["reachable_angle_inflation"])
        if mismatch:
            innovation_radius = 0.0 if residuals["constant_acceleration"] is None else residuals["constant_acceleration"]
            reachable_inflation = max(nominal_radius, innovation_radius, previous_inflation) + mismatch_process_std * dt
        else:
            reachable_inflation = nominal_radius

        outputs[obstacle_id] = {
            **current,
            "status": status,
            "selected_model": selected,
            "candidate_model": candidate,
            "candidate_model_streak": candidate_streak,
            "mismatch_active": mismatch,
            "recovery_inlier_streak": recovery_streak,
            "innovation_residuals": residuals,
            "normalized_constant_acceleration_innovation": normalized,
            "reachable_angle_inflation": reachable_inflation,
            "orientation_world": orientation,
            "angular_velocity_world": omega,
            "angular_acceleration_world": alpha,
            "authority": _authority(),
        }

    return {
        "schema_version": "worldmodel-adaptive-rotational-model-monitor/1.0",
        "time": time,
        "acceleration_estimator": acceleration,
        "model_states": outputs,
        "retired_track_ids": acceleration["retired_track_ids"],
        "authority": _authority(),
    }


__all__ = [
    "initialize_adaptive_rotational_model_monitor",
    "update_adaptive_rotational_model_monitor",
]
