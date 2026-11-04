"""Derive conservative local linear barriers from structured environment tracks."""
from __future__ import annotations

import numpy as np

from .contracts import ContractValidationError


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def derive_environment_barriers(sensor_world, confidence_sigma=3.0):
    if sensor_world.get("schema_version") != "worldmodel-sensor-driven-physical-world/1.0":
        raise ContractValidationError("barrier source world differs")
    sigma = float(confidence_sigma)
    if not np.isfinite(sigma) or sigma < 0.0:
        raise ContractValidationError("barrier confidence differs")
    observed = sensor_world.get("observed_world", {})
    temporal = observed.get("temporal_world", {})
    bodies = temporal.get("bodies")
    tracker = observed.get("tracker", {})
    tracks = tracker.get("tracks")
    if not isinstance(bodies, list) or not bodies or not isinstance(tracks, list):
        raise ContractValidationError("barrier tracked world differs")
    positions = np.asarray([body["pose"]["position"] for body in bodies], float)
    rotations = np.asarray([body["pose"]["rotation"] for body in bodies], float)
    if positions.shape != (len(bodies), 3) or rotations.shape != (len(bodies), 3, 3):
        raise ContractValidationError("barrier body geometry differs")
    if not np.isfinite(positions).all() or not np.isfinite(rotations).all():
        raise ContractValidationError("barrier body geometry is nonfinite")

    rows = []
    ignored = []
    seen = set()
    for track in tracks:
        track_id = track.get("track_id")
        if not isinstance(track_id, str) or not track_id or track_id in seen:
            raise ContractValidationError("barrier track identity differs")
        seen.add(track_id)
        missed = track.get("missed_steps")
        if not isinstance(missed, int) or isinstance(missed, bool) or missed < 0:
            raise ContractValidationError("barrier track liveness differs")
        if missed > 0:
            ignored.append({"track_id": track_id, "reason": "missed_track"})
            continue
        a = track.get("body_a")
        b = track.get("body_b")
        if (
            not isinstance(a, int)
            or isinstance(a, bool)
            or not 0 <= a < len(bodies)
            or not isinstance(b, int)
            or isinstance(b, bool)
            or b < -1
            or b >= len(bodies)
            or b == a
        ):
            raise ContractValidationError("barrier body identity differs")
        normal_coordinates = np.asarray(track.get("normal_coordinates"), float)
        if normal_coordinates.shape != (3,) or not np.isfinite(normal_coordinates).all():
            raise ContractValidationError("barrier normal differs")
        if b < 0:
            normal = normal_coordinates
            expected_frame = "world"
        else:
            normal = rotations[b] @ normal_coordinates
            expected_frame = "body_b"
        if track.get("normal_frame") != expected_frame:
            raise ContractValidationError("barrier normal frame differs")
        norm = float(np.linalg.norm(normal))
        if norm <= 1e-12:
            raise ContractValidationError("barrier normal is zero")
        normal = normal / norm
        gap_mean = float(track.get("gap_mean", np.nan))
        gap_var = float(track.get("gap_var", np.nan))
        if not np.isfinite(gap_mean) or not np.isfinite(gap_var) or gap_var < 0.0:
            raise ContractValidationError("barrier gap uncertainty differs")
        lower_gap = gap_mean - sigma * np.sqrt(gap_var)
        row = np.zeros(3 * len(bodies))
        row[3 * a : 3 * a + 3] = -normal
        if b >= 0:
            row[3 * b : 3 * b + 3] = normal
        bound = float(lower_gap + row @ positions.reshape(-1))
        rows.append(
            {
                "track_id": track_id,
                "body_a": a,
                "body_b": b,
                "normal_world": normal,
                "gap_mean": gap_mean,
                "gap_std": float(np.sqrt(gap_var)),
                "lower_confidence_gap": float(lower_gap),
                "matrix_row": row,
                "bound": bound,
            }
        )
    rows.sort(key=lambda item: item["track_id"])
    ignored.sort(key=lambda item: item["track_id"])
    matrix = np.asarray([item["matrix_row"] for item in rows], float)
    if not rows:
        matrix = np.zeros((0, 3 * len(bodies)))
    bound = np.asarray([item["bound"] for item in rows], float)
    lower = np.asarray([item["lower_confidence_gap"] for item in rows], float)
    return {
        "schema_version": "worldmodel-environment-barriers/1.0",
        "status": "derived_environment_barriers" if rows else "no_live_environment_barriers",
        "barrier_matrix": matrix,
        "barrier_bound": bound,
        "reference_positions_world": positions,
        "reference_barrier_values": lower,
        "barriers": rows,
        "ignored_tracks": ignored,
        "confidence_sigma": sigma,
        "conservative_set_initially_feasible": bool(np.all(lower >= 0.0)),
        "proposal_only": True,
        "authority": _authority(),
    }


__all__ = ["derive_environment_barriers"]
