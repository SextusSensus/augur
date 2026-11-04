"""Gap-safe local-cubic angular-jerk extraction in SO(3) logarithm charts."""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError
from .extent_rotation_state_estimator import _so3_log


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def _segments(observations):
    if not isinstance(observations, Sequence) or isinstance(observations, (str, bytes)) or not observations:
        raise ContractValidationError("angular jerk observations differ")
    segments, current, previous_time = [], [], None
    for index, observation in enumerate(observations):
        if not isinstance(observation, Mapping) or set(observation) != {"timestamp", "observed", "orientation_world"}:
            raise ContractValidationError("angular jerk observation fields differ")
        timestamp = observation["timestamp"]
        observed = observation["observed"]
        if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)) or not math.isfinite(float(timestamp)):
            raise ContractValidationError("angular jerk timestamp differs")
        timestamp = float(timestamp)
        if previous_time is not None and timestamp <= previous_time:
            raise ContractValidationError("angular jerk timestamps are not strictly increasing")
        previous_time = timestamp
        if not isinstance(observed, (bool, np.bool_)):
            raise ContractValidationError("angular jerk visibility differs")
        if not observed:
            if observation["orientation_world"] is not None:
                raise ContractValidationError("missed angular jerk orientation differs")
            if current:
                segments.append(current)
                current = []
            continue
        orientation = np.asarray(observation["orientation_world"], dtype=float)
        if (
            orientation.shape != (3, 3) or not np.isfinite(orientation).all()
            or not np.allclose(orientation.T @ orientation, np.eye(3), rtol=0, atol=1e-10)
            or abs(np.linalg.det(orientation) - 1) > 1e-10
        ):
            raise ContractValidationError("angular jerk orientation differs")
        current.append((index, timestamp, orientation))
    if current:
        segments.append(current)
    return segments


def derive_sensor_angular_jerk_episode(
    observations,
    *,
    orientation_noise_bound_rad,
    jerk_quantum_rad_s3=1,
    minimum_samples=4,
    minimum_time_span=1e-3,
    logarithm_chart_limit_rad=3.0,
):
    noise = float(orientation_noise_bound_rad)
    span = float(minimum_time_span)
    chart = float(logarithm_chart_limit_rad)
    if (
        not math.isfinite(noise) or noise < 0
        or not isinstance(jerk_quantum_rad_s3, int) or isinstance(jerk_quantum_rad_s3, bool) or jerk_quantum_rad_s3 <= 0
        or not isinstance(minimum_samples, int) or isinstance(minimum_samples, bool) or minimum_samples < 4
        or not math.isfinite(span) or span <= 0
        or not math.isfinite(chart) or not 0 < chart < math.pi
    ):
        raise ContractValidationError("angular jerk extraction policy differs")
    segments = _segments(observations)
    fits = []
    rejected = []
    for segment_index, segment in enumerate(segments):
        if len(segment) < minimum_samples:
            rejected.append({"segment_index": segment_index, "reason": "insufficient_samples", "samples": len(segment)})
            continue
        reference_index, t0, reference = segment[0]
        relative_times = np.asarray([timestamp - t0 for _, timestamp, _ in segment], dtype=float)
        if relative_times[-1] < span:
            rejected.append({"segment_index": segment_index, "reason": "insufficient_time_span", "samples": len(segment)})
            continue
        vectors = []
        chart_invalid = False
        for _, _, orientation in segment:
            vector = _so3_log(orientation @ reference.T)
            if np.linalg.norm(vector) >= chart:
                chart_invalid = True
            vectors.append(vector)
        if chart_invalid:
            rejected.append({"segment_index": segment_index, "reason": "logarithm_chart_invalid", "samples": len(segment)})
            continue
        design = np.column_stack((relative_times, 0.5 * relative_times**2, relative_times**3 / 6))
        if np.linalg.matrix_rank(design) < 3:
            rejected.append({"segment_index": segment_index, "reason": "rank_deficient_time_design", "samples": len(segment)})
            continue
        operator = np.linalg.pinv(design)
        coefficients = operator @ np.asarray(vectors)
        jerk = coefficients[2]
        # Each relative log observation contains at most two declared endpoint
        # orientation errors. The l1 operator row gives a deterministic norm bound.
        propagated = 2 * noise * float(np.sum(np.abs(operator[2])))
        upper = float(np.linalg.norm(jerk) + propagated)
        fits.append({
            "segment_index": segment_index,
            "source_observation_indices": [index for index, _, _ in segment],
            "samples": len(segment),
            "time_span": float(relative_times[-1]),
            "angular_jerk_world": jerk,
            "point_jerk_norm": float(np.linalg.norm(jerk)),
            "propagated_jerk_error_bound": propagated,
            "upper_jerk_norm": upper,
            "design_rank": 3,
        })
    if not fits:
        return {
            "schema_version": "worldmodel-sensor-angular-jerk-episode/1.0",
            "status": "abstained_no_identifiable_jerk_segment",
            "segment_fits": [],
            "rejected_segments": rejected,
            "maximum_upper_jerk_norm": None,
            "maximum_angular_jerk_quanta": None,
            "jerk_quantum_rad_s3": jerk_quantum_rad_s3,
            "authority": _authority(),
        }
    maximum = max(item["upper_jerk_norm"] for item in fits)
    quanta = int(math.ceil(maximum / jerk_quantum_rad_s3))
    return {
        "schema_version": "worldmodel-sensor-angular-jerk-episode/1.0",
        "status": "sensor_angular_jerk_episode_derived",
        "segment_fits": fits,
        "rejected_segments": rejected,
        "maximum_upper_jerk_norm": maximum,
        "maximum_angular_jerk_quanta": quanta,
        "jerk_quantum_rad_s3": jerk_quantum_rad_s3,
        "segments_considered": len(segments),
        "segments_fitted": len(fits),
        "authority": _authority(),
    }


__all__ = ["derive_sensor_angular_jerk_episode"]
