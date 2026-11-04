"""Exact integer-quantum grouped conformal calibration for angular jerk."""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence

from scipy.stats import beta

from .contracts import ContractValidationError
from .sealed_evaluation import canonical

MAX_QUANTA = 2**63 - 1


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def _validate_records(records):
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)) or not records:
        raise ContractValidationError("integer angular jerk records differ")
    output = []
    seen = set()
    fields = {"episode_id", "embodiment", "motion_regime", "maximum_angular_jerk_quanta"}
    for record in records:
        if not isinstance(record, Mapping) or set(record) != fields:
            raise ContractValidationError("integer angular jerk fields differ")
        episode_id = record["episode_id"]
        embodiment = record["embodiment"]
        regime = record["motion_regime"]
        value = record["maximum_angular_jerk_quanta"]
        if (
            not isinstance(episode_id, str) or not episode_id or episode_id in seen
            or not isinstance(embodiment, str) or not embodiment
            or not isinstance(regime, str) or not regime
            or not isinstance(value, int) or isinstance(value, bool)
            or value < 0 or value > MAX_QUANTA
        ):
            raise ContractValidationError("integer angular jerk episode differs")
        seen.add(episode_id)
        output.append({
            "episode_id": episode_id,
            "embodiment": embodiment,
            "motion_regime": regime,
            "maximum_angular_jerk_quanta": value,
        })
    return output


def calibrate_integer_angular_jerk(
    records, *, alpha_numerator=1, alpha_denominator=10,
    jerk_quantum_rad_s3=1, minimum_group_episodes=10,
):
    integers = (alpha_numerator, alpha_denominator, jerk_quantum_rad_s3, minimum_group_episodes)
    if any(not isinstance(value, int) or isinstance(value, bool) for value in integers):
        raise ContractValidationError("integer angular jerk policy differs")
    if (
        alpha_numerator <= 0 or alpha_denominator <= alpha_numerator
        or jerk_quantum_rad_s3 <= 0 or jerk_quantum_rad_s3 > MAX_QUANTA
        or minimum_group_episodes <= 0
    ):
        raise ContractValidationError("integer angular jerk policy differs")
    episodes = _validate_records(records)
    grouped = {}
    for episode in episodes:
        grouped.setdefault((episode["embodiment"], episode["motion_regime"]), []).append(
            episode["maximum_angular_jerk_quanta"]
        )
    groups = {}
    for key, values in sorted(grouped.items()):
        if len(values) < minimum_group_episodes:
            continue
        ordered = sorted(values)
        # ceil((n+1) * (1-alpha)) using integer arithmetic.
        numerator = (len(ordered) + 1) * (alpha_denominator - alpha_numerator)
        rank = min(len(ordered), (numerator + alpha_denominator - 1) // alpha_denominator)
        groups[f"{key[0]}::{key[1]}"] = {
            "embodiment": key[0],
            "motion_regime": key[1],
            "episodes": len(ordered),
            "rank_one_based": rank,
            "angular_jerk_bound_quanta": ordered[rank - 1],
        }
    core = {
        "schema_version": "worldmodel-integer-angular-jerk-conformal/1.0",
        "alpha_numerator": alpha_numerator,
        "alpha_denominator": alpha_denominator,
        "jerk_quantum_rad_s3": jerk_quantum_rad_s3,
        "minimum_group_episodes": minimum_group_episodes,
        "groups": groups,
        "fit_episode_ids": sorted(item["episode_id"] for item in episodes),
        "calibration_data_sha256": hashlib.sha256(canonical(sorted(episodes, key=lambda x: x["episode_id"]))).hexdigest(),
        "fit_role": "integer_calibration_only",
        "authority": _authority(),
    }
    core["calibration_id"] = hashlib.sha256(canonical(core)).hexdigest()[:20]
    return core


def serialize_integer_angular_jerk_calibration(calibration):
    restored = deserialize_integer_angular_jerk_calibration(canonical(calibration))
    return canonical(restored)


def deserialize_integer_angular_jerk_calibration(payload):
    try:
        value = json.loads(bytes(payload))
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ContractValidationError("integer angular jerk serialization differs") from exc
    expected = {
        "schema_version", "alpha_numerator", "alpha_denominator", "jerk_quantum_rad_s3",
        "minimum_group_episodes", "groups", "fit_episode_ids", "calibration_data_sha256",
        "fit_role", "authority", "calibration_id",
    }
    if not isinstance(value, dict) or set(value) != expected or value.get("schema_version") != "worldmodel-integer-angular-jerk-conformal/1.0":
        raise ContractValidationError("integer angular jerk artifact differs")
    integer_fields = ("alpha_numerator", "alpha_denominator", "jerk_quantum_rad_s3", "minimum_group_episodes")
    if any(not isinstance(value[field], int) or isinstance(value[field], bool) for field in integer_fields):
        raise ContractValidationError("integer angular jerk artifact policy differs")
    for key, group in value.get("groups", {}).items():
        if not isinstance(key, str) or not isinstance(group, dict):
            raise ContractValidationError("integer angular jerk artifact group differs")
        for field in ("episodes", "rank_one_based", "angular_jerk_bound_quanta"):
            if not isinstance(group.get(field), int) or isinstance(group.get(field), bool):
                raise ContractValidationError("integer angular jerk artifact group differs")
    return value


def dispatch_integer_angular_jerk_bound(calibration, embodiment, motion_regime):
    calibration = deserialize_integer_angular_jerk_calibration(canonical(calibration))
    if not isinstance(embodiment, str) or not embodiment or not isinstance(motion_regime, str) or not motion_regime:
        raise ContractValidationError("integer angular jerk deployment group differs")
    group = calibration["groups"].get(f"{embodiment}::{motion_regime}")
    if group is None:
        return {"status": "abstained_unsupported_angular_jerk_group", "angular_jerk_bound": None, "authority": _authority()}
    quanta = group["angular_jerk_bound_quanta"]
    scale = calibration["jerk_quantum_rad_s3"]
    value = quanta * scale
    if value > MAX_QUANTA:
        raise ContractValidationError("dispatched angular jerk bound overflows")
    return {
        "status": "calibrated_angular_jerk_bound",
        "angular_jerk_bound_quanta": quanta,
        "jerk_quantum_rad_s3": scale,
        "angular_jerk_bound": float(value),
        "calibration_id": calibration["calibration_id"],
        "authority": _authority(),
    }


def integer_coverage(calibration, evaluation_records, *, confidence_numerator=95, confidence_denominator=100):
    if (
        not isinstance(confidence_numerator, int) or isinstance(confidence_numerator, bool)
        or not isinstance(confidence_denominator, int) or isinstance(confidence_denominator, bool)
        or confidence_numerator <= 0 or confidence_denominator <= confidence_numerator
    ):
        raise ContractValidationError("integer coverage confidence differs")
    episodes = _validate_records(evaluation_records)
    if set(calibration["fit_episode_ids"]) & {item["episode_id"] for item in episodes}:
        raise ContractValidationError("integer calibration and evaluation overlap")
    rows = {}
    unsupported = 0
    for item in episodes:
        group = calibration["groups"].get(f'{item["embodiment"]}::{item["motion_regime"]}')
        if group is None:
            unsupported += 1
            continue
        row = rows.setdefault(f'{item["embodiment"]}::{item["motion_regime"]}', {"episodes": 0, "covered": 0})
        row["episodes"] += 1
        row["covered"] += int(item["maximum_angular_jerk_quanta"] <= group["angular_jerk_bound_quanta"])
    for row in rows.values():
        row["empirical_coverage"] = row["covered"] / row["episodes"]
        tail = (1 - confidence_numerator / confidence_denominator) / 2
        row["clopper_pearson_interval"] = [
            0.0 if row["covered"] == 0 else float(beta.ppf(tail, row["covered"], row["episodes"] - row["covered"] + 1)),
            1.0 if row["covered"] == row["episodes"] else float(beta.ppf(1 - tail, row["covered"] + 1, row["episodes"] - row["covered"])),
        ]
    return {"groups": dict(sorted(rows.items())), "unsupported": unsupported, "confidence_numerator": confidence_numerator, "confidence_denominator": confidence_denominator, "authority": _authority()}


__all__ = ["MAX_QUANTA", "calibrate_integer_angular_jerk", "serialize_integer_angular_jerk_calibration", "deserialize_integer_angular_jerk_calibration", "dispatch_integer_angular_jerk_bound", "integer_coverage"]
