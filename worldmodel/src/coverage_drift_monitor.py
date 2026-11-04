"""Groupwise anytime-valid Bernoulli exceedance e-processes."""
from __future__ import annotations

import math
from collections.abc import Mapping

from .contracts import ContractValidationError


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def initialize_coverage_drift_monitor(
    calibration_id, *, alpha=0.1, alternative_exceedance_probability=0.3, alarm_delta=0.05
):
    if not isinstance(calibration_id, str) or not calibration_id:
        raise ContractValidationError("coverage drift calibration identity differs")
    alpha = float(alpha)
    alternative = float(alternative_exceedance_probability)
    delta = float(alarm_delta)
    if (
        not all(math.isfinite(value) for value in (alpha, alternative, delta))
        or not 0 < alpha < alternative < 1
        or not 0 < delta < 1
    ):
        raise ContractValidationError("coverage drift policy differs")
    return {
        "schema_version": "worldmodel-anytime-coverage-drift-monitor/1.0",
        "calibration_id": calibration_id,
        "alpha": alpha,
        "alternative_exceedance_probability": alternative,
        "alarm_delta": delta,
        "log_alarm_threshold": -math.log(delta),
        "groups": {},
        "events_processed": 0,
        "authority": _authority(),
    }


def _key(event):
    fields = ("sensor_device", "estimator_version", "motion_regime")
    labels = tuple(event.get(field) for field in fields)
    if any(not isinstance(value, str) or not value for value in labels):
        raise ContractValidationError("coverage drift group differs")
    return "::".join(labels)


def update_coverage_drift_monitor(previous, event):
    if previous.get("schema_version") != "worldmodel-anytime-coverage-drift-monitor/1.0":
        raise ContractValidationError("coverage drift population differs")
    if not isinstance(event, Mapping) or set(event) != {
        "calibration_id", "sensor_device", "estimator_version", "motion_regime",
        "sequence_index", "exceeded",
    }:
        raise ContractValidationError("coverage drift event fields differ")
    if event["calibration_id"] != previous["calibration_id"]:
        raise ContractValidationError("coverage drift artifact changed without reinitialization")
    sequence = event["sequence_index"]
    exceeded = event["exceeded"]
    if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0 or not isinstance(exceeded, bool):
        raise ContractValidationError("coverage drift outcome differs")
    key = _key(event)
    groups = {name: dict(value) for name, value in previous["groups"].items()}
    old = groups.get(key, {
        "next_sequence_index": 0,
        "observations": 0,
        "exceedances": 0,
        "log_e_value": 0.0,
        "maximum_log_e_value": 0.0,
        "alarmed": False,
        "alarm_sequence_index": None,
        "bound_available": True,
    })
    if sequence != old["next_sequence_index"]:
        raise ContractValidationError("coverage drift sequence differs")
    alpha = previous["alpha"]
    alternative = previous["alternative_exceedance_probability"]
    factor = alternative / alpha if exceeded else (1 - alternative) / (1 - alpha)
    log_factor = math.log(factor)
    log_e = old["log_e_value"] + log_factor
    maximum = max(old["maximum_log_e_value"], log_e)
    alarmed = bool(old["alarmed"] or maximum >= previous["log_alarm_threshold"])
    alarm_index = old["alarm_sequence_index"]
    if alarmed and alarm_index is None:
        alarm_index = sequence
    groups[key] = {
        "next_sequence_index": sequence + 1,
        "observations": old["observations"] + 1,
        "exceedances": old["exceedances"] + int(exceeded),
        "last_factor": factor,
        "last_log_factor": log_factor,
        "log_e_value": log_e,
        "maximum_log_e_value": maximum,
        "alarmed": alarmed,
        "alarm_sequence_index": alarm_index,
        "bound_available": not alarmed,
    }
    return {
        **previous,
        "groups": dict(sorted(groups.items())),
        "events_processed": previous["events_processed"] + 1,
        "authority": _authority(),
    }


def gate_calibrated_bound(monitor, dispatch, sensor_device, estimator_version, motion_regime):
    if monitor.get("schema_version") != "worldmodel-anytime-coverage-drift-monitor/1.0" or not isinstance(dispatch, Mapping):
        raise ContractValidationError("coverage drift gate inputs differ")
    key = "::".join((sensor_device, estimator_version, motion_regime))
    group = monitor["groups"].get(key)
    if dispatch.get("status", "").startswith("abstained_"):
        return {**dispatch, "coverage_monitor_status": "upstream_bound_unavailable", "authority": _authority()}
    if dispatch.get("calibration_id") != monitor["calibration_id"]:
        raise ContractValidationError("coverage drift gate calibration differs")
    if group is not None and group["alarmed"]:
        output = {key: value for key, value in dispatch.items() if "bound" not in key}
        output.update({
            "status": "abstained_coverage_drift_alarm",
            "orientation_noise_bound_rad": None,
            "coverage_monitor_status": "alarmed_bound_withdrawn",
            "alarm_sequence_index": group["alarm_sequence_index"],
            "authority": _authority(),
        })
        return output
    return {**dispatch, "coverage_monitor_status": "available_no_alarm", "authority": _authority()}


__all__ = ["initialize_coverage_drift_monitor", "update_coverage_drift_monitor", "gate_calibrated_bound"]
