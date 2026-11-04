"""Provenance-bound grouped conformal calibration of SO(3) orientation error."""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence

import numpy as np
from scipy.stats import beta

from .contracts import ContractValidationError
from .extent_rotation_state_estimator import _so3_log
from .sealed_evaluation import canonical

PROVENANCE = {"synthetic_truth", "metrology", "motion_capture", "reference_estimator"}


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def _rotation(value):
    rotation = np.asarray(value, dtype=float)
    if (
        rotation.shape != (3, 3) or not np.isfinite(rotation).all()
        or not np.allclose(rotation.T @ rotation, np.eye(3), rtol=0, atol=1e-10)
        or abs(np.linalg.det(rotation) - 1) > 1e-10
    ):
        raise ContractValidationError("orientation noise rotation differs")
    return rotation


def geodesic_orientation_residual(reference_orientation, observed_orientation):
    reference = _rotation(reference_orientation)
    observed = _rotation(observed_orientation)
    return float(np.linalg.norm(_so3_log(observed @ reference.T)))


def quantize_orientation_residual_upward(residual_rad, quantum_microrad=1):
    residual = float(residual_rad)
    if (
        not math.isfinite(residual) or residual < 0
        or not isinstance(quantum_microrad, int) or isinstance(quantum_microrad, bool)
        or quantum_microrad <= 0
    ):
        raise ContractValidationError("orientation residual quantization differs")
    scaled = residual * 1_000_000 / quantum_microrad
    nearest = round(scaled)
    # Remove only floating evaluation noise around an exactly represented quantum.
    if abs(scaled - nearest) <= 32 * math.ulp(max(1.0, abs(scaled))):
        scaled = float(nearest)
    return int(math.ceil(scaled))


def _extract(records, quantum_microrad):
    fields = {
        "pair_id", "sensor_device", "estimator_version", "motion_regime",
        "reference_provenance", "reference_orientation_world", "observed_orientation_world",
    }
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)) or not records:
        raise ContractValidationError("orientation calibration records differ")
    output, seen = [], set()
    for record in records:
        if not isinstance(record, Mapping) or set(record) != fields:
            raise ContractValidationError("orientation calibration fields differ")
        pair_id = record["pair_id"]
        labels = (record["sensor_device"], record["estimator_version"], record["motion_regime"])
        provenance = record["reference_provenance"]
        if (
            not isinstance(pair_id, str) or not pair_id or pair_id in seen
            or any(not isinstance(value, str) or not value for value in labels)
            or provenance not in PROVENANCE
        ):
            raise ContractValidationError("orientation calibration identity differs")
        seen.add(pair_id)
        residual = geodesic_orientation_residual(
            record["reference_orientation_world"], record["observed_orientation_world"]
        )
        output.append({
            "pair_id": pair_id,
            "sensor_device": labels[0],
            "estimator_version": labels[1],
            "motion_regime": labels[2],
            "reference_provenance": provenance,
            "residual_quanta": quantize_orientation_residual_upward(residual, quantum_microrad),
        })
    return output


def calibrate_orientation_noise(
    records, *, alpha_numerator=1, alpha_denominator=10,
    quantum_microrad=1, minimum_group_pairs=10,
):
    values = (alpha_numerator, alpha_denominator, quantum_microrad, minimum_group_pairs)
    if any(not isinstance(value, int) or isinstance(value, bool) for value in values):
        raise ContractValidationError("orientation calibration policy differs")
    if alpha_numerator <= 0 or alpha_denominator <= alpha_numerator or quantum_microrad <= 0 or minimum_group_pairs <= 0:
        raise ContractValidationError("orientation calibration policy differs")
    pairs = _extract(records, quantum_microrad)
    grouped = {}
    for pair in pairs:
        key = (pair["sensor_device"], pair["estimator_version"], pair["motion_regime"])
        grouped.setdefault(key, []).append(pair)
    groups = {}
    for key, rows in sorted(grouped.items()):
        if len(rows) < minimum_group_pairs:
            continue
        provenances = sorted({row["reference_provenance"] for row in rows})
        if len(provenances) != 1:
            raise ContractValidationError("orientation reference provenance is mixed within group")
        ordered = sorted(row["residual_quanta"] for row in rows)
        numerator = (len(ordered) + 1) * (alpha_denominator - alpha_numerator)
        rank = min(len(ordered), (numerator + alpha_denominator - 1) // alpha_denominator)
        groups["::".join(key)] = {
            "sensor_device": key[0], "estimator_version": key[1], "motion_regime": key[2],
            "reference_provenance": provenances[0], "pairs": len(rows),
            "rank_one_based": rank, "orientation_noise_bound_quanta": ordered[rank - 1],
        }
    core = {
        "schema_version": "worldmodel-orientation-noise-conformal/1.0",
        "alpha_numerator": alpha_numerator, "alpha_denominator": alpha_denominator,
        "quantum_microrad": quantum_microrad, "minimum_group_pairs": minimum_group_pairs,
        "groups": groups, "fit_pair_ids": sorted(row["pair_id"] for row in pairs),
        "calibration_data_sha256": hashlib.sha256(canonical(sorted(pairs, key=lambda x: x["pair_id"]))).hexdigest(),
        "fit_role": "paired_reference_calibration_only", "authority": _authority(),
    }
    core["calibration_id"] = hashlib.sha256(canonical(core)).hexdigest()[:20]
    return core


def serialize_orientation_noise_calibration(calibration):
    return canonical(deserialize_orientation_noise_calibration(canonical(calibration)))


def deserialize_orientation_noise_calibration(payload):
    try:
        value = json.loads(bytes(payload))
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ContractValidationError("orientation calibration serialization differs") from exc
    required = {
        "schema_version", "alpha_numerator", "alpha_denominator", "quantum_microrad",
        "minimum_group_pairs", "groups", "fit_pair_ids", "calibration_data_sha256",
        "fit_role", "authority", "calibration_id",
    }
    if not isinstance(value, dict) or set(value) != required or value.get("schema_version") != "worldmodel-orientation-noise-conformal/1.0":
        raise ContractValidationError("orientation calibration artifact differs")
    for group in value.get("groups", {}).values():
        if group.get("reference_provenance") not in PROVENANCE or any(
            not isinstance(group.get(field), int) or isinstance(group.get(field), bool)
            for field in ("pairs", "rank_one_based", "orientation_noise_bound_quanta")
        ):
            raise ContractValidationError("orientation calibration artifact group differs")
    return value


def dispatch_orientation_noise_bound(calibration, sensor_device, estimator_version, motion_regime):
    calibration = deserialize_orientation_noise_calibration(canonical(calibration))
    labels = (sensor_device, estimator_version, motion_regime)
    if any(not isinstance(value, str) or not value for value in labels):
        raise ContractValidationError("orientation calibration dispatch group differs")
    group = calibration["groups"].get("::".join(labels))
    if group is None:
        return {"status": "abstained_unsupported_orientation_noise_group", "orientation_noise_bound_rad": None, "authority": _authority()}
    bound = group["orientation_noise_bound_quanta"] * calibration["quantum_microrad"] * 1e-6
    return {
        "status": "calibrated_orientation_noise_bound",
        "orientation_noise_bound_quanta": group["orientation_noise_bound_quanta"],
        "quantum_microrad": calibration["quantum_microrad"],
        "orientation_noise_bound_rad": bound,
        "reference_provenance": group["reference_provenance"],
        "calibration_id": calibration["calibration_id"], "authority": _authority(),
    }


def audit_orientation_noise_coverage(calibration, records, *, confidence=0.95):
    confidence = float(confidence)
    if not math.isfinite(confidence) or not 0 < confidence < 1:
        raise ContractValidationError("orientation coverage confidence differs")
    pairs = _extract(records, calibration["quantum_microrad"])
    if set(calibration["fit_pair_ids"]) & {row["pair_id"] for row in pairs}:
        raise ContractValidationError("orientation calibration and evaluation overlap")
    groups, unsupported = {}, 0
    for row in pairs:
        key = f'{row["sensor_device"]}::{row["estimator_version"]}::{row["motion_regime"]}'
        group = calibration["groups"].get(key)
        if group is None:
            unsupported += 1; continue
        item = groups.setdefault(key, {"pairs": 0, "covered": 0})
        item["pairs"] += 1; item["covered"] += int(row["residual_quanta"] <= group["orientation_noise_bound_quanta"])
    tail = (1 - confidence) / 2
    for row in groups.values():
        k, n = row["covered"], row["pairs"]
        row["empirical_coverage"] = k / n
        row["clopper_pearson_interval"] = [0.0 if k == 0 else float(beta.ppf(tail, k, n-k+1)), 1.0 if k == n else float(beta.ppf(1-tail, k+1, n-k))]
    return {"groups": dict(sorted(groups.items())), "unsupported_pairs": unsupported, "evaluation_pair_ids": sorted(row["pair_id"] for row in pairs), "authority": _authority()}


__all__ = ["PROVENANCE", "geodesic_orientation_residual", "quantize_orientation_residual_upward", "calibrate_orientation_noise", "serialize_orientation_noise_calibration", "deserialize_orientation_noise_calibration", "dispatch_orientation_noise_bound", "audit_orientation_noise_coverage"]
