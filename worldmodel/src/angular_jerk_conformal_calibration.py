"""Grouped split-conformal upper bounds for episode-level angular jerk."""
from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping, Sequence

import numpy as np
from scipy.stats import beta

from .contracts import ContractValidationError
from .sealed_evaluation import canonical


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def _records(records, role):
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)) or not records:
        raise ContractValidationError("angular jerk calibration records differ")
    output = []
    seen = set()
    for record in records:
        if not isinstance(record, Mapping) or set(record) != {
            "episode_id", "embodiment", "motion_regime", "maximum_angular_jerk"
        }:
            raise ContractValidationError("angular jerk episode fields differ")
        episode_id = record["episode_id"]
        embodiment = record["embodiment"]
        regime = record["motion_regime"]
        value = record["maximum_angular_jerk"]
        if (
            not isinstance(episode_id, str) or not episode_id or episode_id in seen
            or not isinstance(embodiment, str) or not embodiment
            or not isinstance(regime, str) or not regime
            or isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(float(value)) or float(value) < 0
        ):
            raise ContractValidationError("angular jerk episode differs")
        seen.add(episode_id)
        output.append({
            "episode_id": episode_id,
            "embodiment": embodiment,
            "motion_regime": regime,
            "maximum_angular_jerk": float(value),
            "role": role,
        })
    return output


def calibrate_grouped_angular_jerk(records, *, alpha=0.1, minimum_group_episodes=10):
    alpha = float(alpha)
    if (
        not math.isfinite(alpha) or not 0 < alpha < 1
        or not isinstance(minimum_group_episodes, int)
        or isinstance(minimum_group_episodes, bool) or minimum_group_episodes < 1
    ):
        raise ContractValidationError("angular jerk conformal policy differs")
    episodes = _records(records, "calibration")
    groups = {}
    for record in episodes:
        groups.setdefault((record["embodiment"], record["motion_regime"]), []).append(record)
    calibrated = {}
    unsupported = []
    for key, values in sorted(groups.items()):
        ordered = sorted(float(item["maximum_angular_jerk"]) for item in values)
        if len(ordered) < minimum_group_episodes:
            unsupported.append({"embodiment": key[0], "motion_regime": key[1], "episodes": len(ordered)})
            continue
        rank = min(len(ordered), math.ceil((len(ordered) + 1) * (1 - alpha)))
        calibrated[f"{key[0]}::{key[1]}"] = {
            "embodiment": key[0],
            "motion_regime": key[1],
            "episodes": len(ordered),
            "rank_one_based": rank,
            "angular_jerk_bound": ordered[rank - 1],
        }
    core = {
        "schema_version": "worldmodel-grouped-angular-jerk-conformal/1.0",
        "alpha": alpha,
        "nominal_coverage": 1 - alpha,
        "minimum_group_episodes": minimum_group_episodes,
        "groups": calibrated,
        "unsupported_calibration_groups": unsupported,
        "fit_role": "calibration_only",
        "fit_episode_ids": sorted(item["episode_id"] for item in episodes),
        "calibration_data_sha256": hashlib.sha256(canonical([
            {key: item[key] for key in ("episode_id", "embodiment", "motion_regime", "maximum_angular_jerk")}
            for item in sorted(episodes, key=lambda value: value["episode_id"])
        ])).hexdigest(),
        "authority": _authority(),
    }
    core["calibration_id"] = hashlib.sha256(canonical(core)).hexdigest()[:20]
    return core


def dispatch_angular_jerk_bound(calibration, embodiment, motion_regime):
    if not isinstance(calibration, Mapping) or calibration.get("schema_version") != "worldmodel-grouped-angular-jerk-conformal/1.0":
        raise ContractValidationError("angular jerk calibration artifact differs")
    if not isinstance(embodiment, str) or not embodiment or not isinstance(motion_regime, str) or not motion_regime:
        raise ContractValidationError("angular jerk deployment group differs")
    group = calibration["groups"].get(f"{embodiment}::{motion_regime}")
    if group is None:
        return {
            "status": "abstained_unsupported_angular_jerk_group",
            "angular_jerk_bound": None,
            "embodiment": embodiment,
            "motion_regime": motion_regime,
            "authority": _authority(),
        }
    return {
        "status": "calibrated_angular_jerk_bound",
        "angular_jerk_bound": float(group["angular_jerk_bound"]),
        "embodiment": embodiment,
        "motion_regime": motion_regime,
        "calibration_id": calibration["calibration_id"],
        "authority": _authority(),
    }


def _clopper_pearson(successes, trials, confidence):
    tail = (1 - confidence) / 2
    lower = 0.0 if successes == 0 else float(beta.ppf(tail, successes, trials - successes + 1))
    upper = 1.0 if successes == trials else float(beta.ppf(1 - tail, successes + 1, trials - successes))
    return [lower, upper]


def audit_grouped_angular_jerk_coverage(calibration, evaluation_records, *, confidence=0.95):
    confidence = float(confidence)
    if not math.isfinite(confidence) or not 0 < confidence < 1:
        raise ContractValidationError("angular jerk coverage confidence differs")
    episodes = _records(evaluation_records, "sealed_evaluation")
    calibration_ids = set(calibration.get("fit_episode_ids", ()))
    evaluation_ids = {item["episode_id"] for item in episodes}
    if calibration_ids & evaluation_ids:
        raise ContractValidationError("calibration and sealed evaluation episodes overlap")
    groups = {}
    unsupported = 0
    for record in episodes:
        dispatch = dispatch_angular_jerk_bound(calibration, record["embodiment"], record["motion_regime"])
        if dispatch["angular_jerk_bound"] is None:
            unsupported += 1
            continue
        key = f'{record["embodiment"]}::{record["motion_regime"]}'
        row = groups.setdefault(key, {"episodes": 0, "covered": 0})
        row["episodes"] += 1
        row["covered"] += int(record["maximum_angular_jerk"] <= dispatch["angular_jerk_bound"])
    for row in groups.values():
        row["empirical_coverage"] = row["covered"] / row["episodes"]
        row["clopper_pearson_interval"] = _clopper_pearson(row["covered"], row["episodes"], confidence)
    return {
        "schema_version": "worldmodel-grouped-angular-jerk-coverage/1.0",
        "calibration_id": calibration["calibration_id"],
        "confidence": confidence,
        "groups": dict(sorted(groups.items())),
        "unsupported_evaluation_episodes": unsupported,
        "evaluation_role": "sealed_evaluation_only",
        "evaluation_episode_ids": sorted(evaluation_ids),
        "evaluation_data_sha256": hashlib.sha256(canonical([
            {key: item[key] for key in ("episode_id", "embodiment", "motion_regime", "maximum_angular_jerk")}
            for item in sorted(episodes, key=lambda value: value["episode_id"])
        ])).hexdigest(),
        "authority": _authority(),
    }


__all__ = ["calibrate_grouped_angular_jerk", "dispatch_angular_jerk_bound", "audit_grouped_angular_jerk_coverage"]
