"""Hash-chained pre-label commitments with event-order coverage monitoring."""
from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping

from .contracts import ContractValidationError
from .coverage_drift_monitor import (
    gate_calibrated_bound,
    initialize_coverage_drift_monitor,
    update_coverage_drift_monitor,
)
from .sealed_evaluation import canonical


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def _digest(value, name):
    if not isinstance(value, str) or len(value) != 64:
        raise ContractValidationError(f"{name} differs")
    try:
        int(value, 16)
    except ValueError as exc:
        raise ContractValidationError(f"{name} differs") from exc
    return value.lower()


def _group_key(device, version, regime):
    values = (device, version, regime)
    if any(not isinstance(value, str) or not value for value in values):
        raise ContractValidationError("delayed label group differs")
    return "::".join(values)


def initialize_delayed_label_ledger(
    calibration_id, *, minimum_label_completion=0.8,
    alpha=0.1, alternative_exceedance_probability=0.3, alarm_delta=0.05,
):
    completion = float(minimum_label_completion)
    if not math.isfinite(completion) or not 0 < completion <= 1:
        raise ContractValidationError("delayed label completion policy differs")
    monitor = initialize_coverage_drift_monitor(
        calibration_id, alpha=alpha,
        alternative_exceedance_probability=alternative_exceedance_probability,
        alarm_delta=alarm_delta,
    )
    return {
        "schema_version": "worldmodel-delayed-label-ledger/1.0",
        "calibration_id": calibration_id,
        "minimum_label_completion": completion,
        "groups": {},
        "coverage_monitor": monitor,
        "audit_log": [],
        "ledger_head_sha256": "0" * 64,
        "authority": _authority(),
    }


def _append(state, operation):
    payload = {"previous_sha256": state["ledger_head_sha256"], "operation": operation}
    entry_hash = hashlib.sha256(canonical(payload)).hexdigest()
    return {
        **state,
        "audit_log": state["audit_log"] + [{**payload, "entry_sha256": entry_hash}],
        "ledger_head_sha256": entry_hash,
        "authority": _authority(),
    }


def commit_prediction_bound(previous, commitment):
    if previous.get("schema_version") != "worldmodel-delayed-label-ledger/1.0":
        raise ContractValidationError("delayed label population differs")
    required = {
        "calibration_id", "sensor_device", "estimator_version", "motion_regime",
        "event_sequence", "observation_timestamp", "commit_timestamp",
        "prediction_sha256", "dispatched_bound_rad",
    }
    if not isinstance(commitment, Mapping) or set(commitment) != required:
        raise ContractValidationError("delayed label commitment fields differ")
    if commitment["calibration_id"] != previous["calibration_id"]:
        raise ContractValidationError("delayed label commitment calibration differs")
    key = _group_key(commitment["sensor_device"], commitment["estimator_version"], commitment["motion_regime"])
    sequence = commitment["event_sequence"]
    observation_time = float(commitment["observation_timestamp"])
    commit_time = float(commitment["commit_timestamp"])
    bound = float(commitment["dispatched_bound_rad"])
    if (
        not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0
        or not all(math.isfinite(value) for value in (observation_time, commit_time, bound))
        or commit_time < observation_time or bound < 0
    ):
        raise ContractValidationError("delayed label commitment differs")
    groups = {name: {**group, "events": [dict(event) for event in group["events"]]} for name, group in previous["groups"].items()}
    group = groups.get(key, {
        "next_commit_sequence": 0, "drain_event_sequence": 0, "monitor_sequence": 0,
        "resolved": 0, "censored": 0, "pending": 0,
        "label_completion": 1.0, "monitoring_available": True, "events": [],
    })
    if sequence != group["next_commit_sequence"]:
        raise ContractValidationError("delayed label commitment sequence differs")
    event = {
        "event_sequence": sequence, "observation_timestamp": observation_time,
        "commit_timestamp": commit_time,
        "prediction_sha256": _digest(commitment["prediction_sha256"], "prediction digest"),
        "dispatched_bound_rad": bound, "status": "pending",
        "reference_sha256": None, "label_arrival_timestamp": None, "exceeded": None,
    }
    group["events"].append(event); group["next_commit_sequence"] += 1; group["pending"] += 1
    groups[key] = group
    state = {**previous, "groups": dict(sorted(groups.items())), "authority": _authority()}
    return _append(state, {"kind": "commit", "group": key, **event})


def _drain(state, key):
    groups = {name: {**group, "events": [dict(event) for event in group["events"]]} for name, group in state["groups"].items()}
    group = groups[key]
    monitor = state["coverage_monitor"]
    while group["drain_event_sequence"] < len(group["events"]):
        event = group["events"][group["drain_event_sequence"]]
        if event["status"] == "pending":
            break
        if event["status"] == "resolved":
            device, version, regime = key.split("::")
            monitor = update_coverage_drift_monitor(monitor, {
                "calibration_id": state["calibration_id"], "sensor_device": device,
                "estimator_version": version, "motion_regime": regime,
                "sequence_index": group["monitor_sequence"], "exceeded": event["exceeded"],
            })
            group["monitor_sequence"] += 1
        group["drain_event_sequence"] += 1
    denominator = group["resolved"] + group["censored"]
    group["label_completion"] = 1.0 if denominator == 0 else group["resolved"] / denominator
    group["monitoring_available"] = group["label_completion"] >= state["minimum_label_completion"]
    groups[key] = group
    return {**state, "groups": dict(sorted(groups.items())), "coverage_monitor": monitor, "authority": _authority()}


def resolve_reference_label(previous, label):
    required = {
        "calibration_id", "sensor_device", "estimator_version", "motion_regime",
        "event_sequence", "label_arrival_timestamp", "reference_sha256", "exceeded",
    }
    if not isinstance(label, Mapping) or set(label) != required:
        raise ContractValidationError("delayed reference label fields differ")
    if label["calibration_id"] != previous.get("calibration_id"):
        raise ContractValidationError("delayed reference label calibration differs")
    key = _group_key(label["sensor_device"], label["estimator_version"], label["motion_regime"])
    sequence = label["event_sequence"]
    arrival = float(label["label_arrival_timestamp"])
    exceeded = label["exceeded"]
    if key not in previous["groups"] or not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0 or sequence >= len(previous["groups"][key]["events"]) or not math.isfinite(arrival) or not isinstance(exceeded, bool):
        raise ContractValidationError("delayed reference label differs")
    groups = {name: {**group, "events": [dict(event) for event in group["events"]]} for name, group in previous["groups"].items()}
    group = groups[key]; event = group["events"][sequence]
    if event["status"] != "pending" or arrival < event["commit_timestamp"]:
        raise ContractValidationError("delayed reference label conflicts or predates commitment")
    event.update({"status": "resolved", "reference_sha256": _digest(label["reference_sha256"], "reference digest"), "label_arrival_timestamp": arrival, "exceeded": exceeded})
    group["pending"] -= 1; group["resolved"] += 1; groups[key] = group
    state = {**previous, "groups": dict(sorted(groups.items())), "authority": _authority()}
    state = _append(state, {"kind": "resolve", "group": key, "event_sequence": sequence, "arrival": arrival, "reference_sha256": event["reference_sha256"], "exceeded": exceeded})
    return _drain(state, key)


def censor_expired_labels(previous, *, current_timestamp, timeout):
    current = float(current_timestamp); timeout = float(timeout)
    if not math.isfinite(current) or not math.isfinite(timeout) or timeout <= 0:
        raise ContractValidationError("delayed label timeout differs")
    state = previous
    for key in sorted(state["groups"]):
        groups = {name: {**group, "events": [dict(event) for event in group["events"]]} for name, group in state["groups"].items()}
        group = groups[key]
        changed = []
        for event in group["events"]:
            if event["status"] == "pending" and current - event["commit_timestamp"] >= timeout:
                event["status"] = "censored"; group["pending"] -= 1; group["censored"] += 1; changed.append(event["event_sequence"])
        groups[key] = group; state = {**state, "groups": dict(sorted(groups.items())), "authority": _authority()}
        if changed:
            state = _append(state, {"kind": "censor", "group": key, "event_sequences": changed, "current_timestamp": current, "timeout": timeout})
            state = _drain(state, key)
    return state


def gate_delayed_label_bound(ledger, dispatch, sensor_device, estimator_version, motion_regime):
    key = _group_key(sensor_device, estimator_version, motion_regime)
    group = ledger["groups"].get(key)
    if group is not None and not group["monitoring_available"]:
        return {"status": "abstained_insufficient_label_completion", "orientation_noise_bound_rad": None, "label_completion": group["label_completion"], "authority": _authority()}
    return gate_calibrated_bound(ledger["coverage_monitor"], dispatch, sensor_device, estimator_version, motion_regime)


__all__ = ["initialize_delayed_label_ledger", "commit_prediction_bound", "resolve_reference_label", "censor_expired_labels", "gate_delayed_label_bound"]
