"""Minimal deployment ABI for verified no-code calibration bundles."""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping

from .contracts import ContractValidationError

BUNDLE_SCHEMA = "worldmodel-no-code-calibration-bundle/1.0"
CONFIG_SCHEMA = "worldmodel-portable-rotational-safety-config/1.0"
REQUIRED_STATE_FIELDS = {
    "robot": [
        "body_id", "joint_position", "joint_velocity", "pose.position_world",
        "pose.orientation_world", "linear_velocity_world", "angular_velocity_world",
        "contact_states",
    ],
    "obstacle": [
        "obstacle_id", "center_world", "velocity_world", "center_covariance",
        "velocity_covariance", "orientation_world", "semi_axes_mean", "semi_axes_std",
        "angular_velocity_world", "angular_velocity_covariance",
        "angular_acceleration_world", "angular_acceleration_covariance",
    ],
}
ACTION_INTERFACE = {
    "frame": "world", "force_unit": "N", "torque_unit": "N*m",
    "fields": ["action_id", "force_world", "torque_world", "gripper_command"],
    "proposal_only": True,
}


def _canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True) + "\n").encode()


def _authority():
    return {"proposal_only": True, "runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def load_verified_bundle_bytes(payload):
    if not isinstance(payload, bytes):
        raise ContractValidationError("portable bundle payload differs")
    try:
        bundle = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ContractValidationError("portable bundle is unreadable") from exc
    if payload != _canonical(bundle):
        raise ContractValidationError("portable bundle bytes are not canonical")
    if not isinstance(bundle, dict) or bundle.get("schema_version") != BUNDLE_SCHEMA:
        raise ContractValidationError("portable bundle schema differs")
    sections = bundle.get("sections")
    hashes = bundle.get("section_sha256")
    if not isinstance(sections, dict) or not isinstance(hashes, dict) or set(sections) != set(hashes):
        raise ContractValidationError("portable bundle sections differ")
    for name, value in sections.items():
        if hashes[name] != hashlib.sha256(_canonical(value)).hexdigest():
            raise ContractValidationError("portable bundle section integrity differs")
    without = {key: value for key, value in bundle.items() if key != "bundle_id"}
    if bundle.get("bundle_id") != hashlib.sha256(_canonical(without)).hexdigest():
        raise ContractValidationError("portable bundle identity differs")
    manifest = bundle.get("manifest", {})
    if bundle.get("manifest_sha256") != hashlib.sha256(_canonical(manifest)).hexdigest():
        raise ContractValidationError("portable bundle manifest integrity differs")
    if (
        manifest.get("schema_version") != "worldmodel-no-code-calibration-manifest/1.0"
        or manifest.get("frame") != "world" or manifest.get("angle_unit") != "rad"
        or manifest.get("angular_jerk_unit") != "rad/s^3"
    ):
        raise ContractValidationError("portable bundle units or frame differ")
    status = bundle.get("status", {})
    if status.get("runtime_active") is not False or status.get("hardware_approved") is not False or status.get("execution_authorized") is not False:
        raise ContractValidationError("portable bundle authority differs")
    return bundle


def select_runtime_configuration(bundle, sensor_device, estimator_version, motion_regime, embodiment):
    if bundle.get("schema_version") != BUNDLE_SCHEMA:
        raise ContractValidationError("portable runtime bundle differs")
    labels = (sensor_device, estimator_version, motion_regime, embodiment)
    if any(not isinstance(value, str) or not value for value in labels):
        raise ContractValidationError("portable runtime group differs")
    group_key = "::".join(labels[:3])
    safety = bundle["sections"]["safety_parameters"].get(group_key)
    if safety is None or safety.get("status") != "supported" or safety.get("embodiment") != embodiment:
        return {
            "status": "abstained_unsupported_runtime_group", "runtime_configuration": None,
            "requested_group": {"sensor_device": sensor_device, "estimator_version": estimator_version, "motion_regime": motion_regime, "embodiment": embodiment},
            "authority": _authority(),
        }
    orientation = bundle["sections"]["orientation_calibration"]
    jerk = bundle["sections"]["jerk_calibration"]
    monitor = bundle["sections"]["coverage_monitor_initial_state"]
    ledger = bundle["sections"]["delayed_label_ledger_initial_state"]
    noise = safety.get("orientation_noise_bound_rad")
    jerk_bound = safety.get("angular_jerk_bound")
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0 for value in (noise, jerk_bound)):
        raise ContractValidationError("portable runtime safety bounds differ")
    configuration = {
        "schema_version": CONFIG_SCHEMA,
        "bundle_id": bundle["bundle_id"], "group_key": group_key,
        "sensor_device": sensor_device, "estimator_version": estimator_version,
        "motion_regime": motion_regime, "embodiment": embodiment,
        "frame": "world", "units": {"angle": "rad", "angular_jerk": "rad/s^3", "position": "m", "velocity": "m/s"},
        "reference_provenance": safety["reference_provenance"],
        "orientation_noise_bound_rad": float(noise), "angular_jerk_bound": float(jerk_bound),
        "orientation_calibration_id": orientation["calibration_id"], "jerk_calibration_id": jerk["calibration_id"],
        "drift_monitor_policy": {
            "alpha": monitor["alpha"], "alternative_exceedance_probability": monitor["alternative_exceedance_probability"],
            "alarm_delta": monitor["alarm_delta"], "calibration_id": monitor["calibration_id"],
        },
        "delayed_label_policy": {
            "minimum_label_completion": ledger["minimum_label_completion"],
            "calibration_id": ledger["calibration_id"],
        },
        "required_state_fields": REQUIRED_STATE_FIELDS,
        "action_interface": ACTION_INTERFACE,
        "authority": _authority(),
    }
    configuration["configuration_id"] = hashlib.sha256(_canonical(configuration)).hexdigest()
    return {"status": "portable_runtime_configuration_ready", "runtime_configuration": configuration, "authority": _authority()}


def runtime_configuration_bytes(selection):
    if selection.get("status") != "portable_runtime_configuration_ready":
        raise ContractValidationError("portable runtime configuration is unavailable")
    configuration = selection.get("runtime_configuration")
    identity = configuration.get("configuration_id")
    without = {key: value for key, value in configuration.items() if key != "configuration_id"}
    if identity != hashlib.sha256(_canonical(without)).hexdigest():
        raise ContractValidationError("portable runtime configuration identity differs")
    return _canonical(configuration)


def validate_available_state_fields(configuration, available_state_fields):
    if configuration.get("schema_version") != CONFIG_SCHEMA or not isinstance(available_state_fields, Mapping):
        raise ContractValidationError("portable runtime state interface differs")
    missing = {}
    for population, required in REQUIRED_STATE_FIELDS.items():
        available = available_state_fields.get(population)
        if not isinstance(available, list) or any(not isinstance(value, str) for value in available):
            raise ContractValidationError("portable runtime available state fields differ")
        absent = sorted(set(required) - set(available))
        if absent:
            missing[population] = absent
    return {
        "compatible": not missing, "missing_fields": missing,
        "status": "state_interface_compatible" if not missing else "abstained_incompatible_state_interface",
        "authority": _authority(),
    }


__all__ = ["BUNDLE_SCHEMA", "CONFIG_SCHEMA", "REQUIRED_STATE_FIELDS", "ACTION_INTERFACE", "load_verified_bundle_bytes", "select_runtime_configuration", "runtime_configuration_bytes", "validate_available_state_fields"]
