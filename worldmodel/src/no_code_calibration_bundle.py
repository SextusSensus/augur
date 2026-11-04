"""JSON-only compiler for calibrated rotational safety infrastructure."""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from pathlib import Path

import numpy as np

from .contracts import ContractValidationError
from .coverage_drift_monitor import initialize_coverage_drift_monitor
from .delayed_label_ledger import initialize_delayed_label_ledger
from .integer_angular_jerk_calibration import (
    calibrate_integer_angular_jerk,
    dispatch_integer_angular_jerk_bound,
    integer_coverage,
)
from .orientation_noise_calibration import (
    audit_orientation_noise_coverage,
    calibrate_orientation_noise,
    dispatch_orientation_noise_bound,
)
from .sealed_evaluation import canonical
from .sensor_angular_jerk import derive_sensor_angular_jerk_episode


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def _jsonable(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return value


def _validate_manifest(manifest):
    required = {
        "schema_version", "frame", "angle_unit", "angular_jerk_unit", "groups", "roles",
        "orientation_calibration", "jerk_calibration", "jerk_extraction", "drift_monitor",
        "delayed_labels", "claim_boundaries",
    }
    if not isinstance(manifest, Mapping) or set(manifest) != required or manifest.get("schema_version") != "worldmodel-no-code-calibration-manifest/1.0":
        raise ContractValidationError("no-code calibration manifest differs")
    if manifest["frame"] != "world" or manifest["angle_unit"] != "rad" or manifest["angular_jerk_unit"] != "rad/s^3":
        raise ContractValidationError("no-code calibration units or frame differ")
    if manifest["roles"] != {
        "orientation_calibration": "calibration", "orientation_evaluation": "sealed_evaluation",
        "jerk_calibration": "calibration", "jerk_evaluation": "sealed_evaluation",
    }:
        raise ContractValidationError("no-code calibration roles differ")
    if not isinstance(manifest["groups"], list) or not manifest["groups"]:
        raise ContractValidationError("no-code calibration groups differ")
    group_fields = {"sensor_device", "estimator_version", "motion_regime", "embodiment", "reference_provenance"}
    keys = set()
    for group in manifest["groups"]:
        if not isinstance(group, Mapping) or set(group) != group_fields or any(not isinstance(group[field], str) or not group[field] for field in group_fields):
            raise ContractValidationError("no-code calibration group differs")
        key = (group["sensor_device"], group["estimator_version"], group["motion_regime"])
        if key in keys:
            raise ContractValidationError("no-code calibration group duplicates")
        keys.add(key)
    if not isinstance(manifest["claim_boundaries"], list) or not manifest["claim_boundaries"] or any(not isinstance(x, str) or not x for x in manifest["claim_boundaries"]):
        raise ContractValidationError("no-code calibration claim boundaries differ")
    return json.loads(json.dumps(manifest))


def _policy(mapping, required, name):
    if not isinstance(mapping, Mapping) or set(mapping) != set(required):
        raise ContractValidationError(f"no-code {name} policy differs")
    return mapping


def _episode_records(episodes, manifest_groups, orientation_model, extraction_policy, role):
    if not isinstance(episodes, list) or not episodes:
        raise ContractValidationError("no-code jerk episodes differ")
    output, reports, seen = [], [], set()
    lookup = {(g["sensor_device"], g["estimator_version"], g["motion_regime"]): g for g in manifest_groups}
    fields = {"episode_id", "sensor_device", "estimator_version", "motion_regime", "embodiment", "observations"}
    for episode in sorted(episodes, key=lambda item: item.get("episode_id", "") if isinstance(item, Mapping) else ""):
        if not isinstance(episode, Mapping) or set(episode) != fields or episode["episode_id"] in seen:
            raise ContractValidationError("no-code jerk episode fields differ")
        seen.add(episode["episode_id"])
        key = (episode["sensor_device"], episode["estimator_version"], episode["motion_regime"])
        group = lookup.get(key)
        if group is None or episode["embodiment"] != group["embodiment"]:
            raise ContractValidationError("no-code jerk episode group differs")
        noise = dispatch_orientation_noise_bound(orientation_model, *key)
        if noise["orientation_noise_bound_rad"] is None:
            raise ContractValidationError("no-code jerk episode lacks orientation calibration")
        report = derive_sensor_angular_jerk_episode(
            episode["observations"], orientation_noise_bound_rad=noise["orientation_noise_bound_rad"],
            jerk_quantum_rad_s3=extraction_policy["jerk_quantum_rad_s3"],
            minimum_samples=extraction_policy["minimum_samples"],
            minimum_time_span=extraction_policy["minimum_time_span"],
            logarithm_chart_limit_rad=extraction_policy["logarithm_chart_limit_rad"],
        )
        if report["maximum_angular_jerk_quanta"] is None:
            raise ContractValidationError("no-code jerk episode has no identifiable segment")
        output.append({
            "episode_id": episode["episode_id"], "embodiment": episode["embodiment"],
            "motion_regime": episode["motion_regime"],
            "maximum_angular_jerk_quanta": report["maximum_angular_jerk_quanta"],
        })
        reports.append({"episode_id": episode["episode_id"], "role": role, "report": _jsonable(report)})
    return output, reports


def compile_no_code_calibration_bundle(manifest, inputs):
    manifest = _validate_manifest(manifest)
    input_fields = {"orientation_calibration_records", "orientation_evaluation_records", "jerk_calibration_episodes", "jerk_evaluation_episodes"}
    if not isinstance(inputs, Mapping) or set(inputs) != input_fields:
        raise ContractValidationError("no-code calibration inputs differ")
    orientation_policy = _policy(manifest["orientation_calibration"], ("alpha_numerator", "alpha_denominator", "quantum_microrad", "minimum_group_pairs"), "orientation")
    jerk_policy = _policy(manifest["jerk_calibration"], ("alpha_numerator", "alpha_denominator", "minimum_group_episodes"), "jerk")
    extraction = _policy(manifest["jerk_extraction"], ("jerk_quantum_rad_s3", "minimum_samples", "minimum_time_span", "logarithm_chart_limit_rad"), "extraction")
    drift = _policy(manifest["drift_monitor"], ("alpha", "alternative_exceedance_probability", "alarm_delta"), "drift")
    labels = _policy(manifest["delayed_labels"], ("timeout", "minimum_label_completion"), "labels")
    orientation = calibrate_orientation_noise(inputs["orientation_calibration_records"], **orientation_policy)
    orientation_coverage = audit_orientation_noise_coverage(orientation, inputs["orientation_evaluation_records"])
    jerk_calibration_records, calibration_reports = _episode_records(inputs["jerk_calibration_episodes"], manifest["groups"], orientation, extraction, "calibration")
    jerk_evaluation_records, evaluation_reports = _episode_records(inputs["jerk_evaluation_episodes"], manifest["groups"], orientation, extraction, "sealed_evaluation")
    jerk = calibrate_integer_angular_jerk(jerk_calibration_records, jerk_quantum_rad_s3=extraction["jerk_quantum_rad_s3"], **jerk_policy)
    jerk_coverage = integer_coverage(jerk, jerk_evaluation_records)
    safety = {}
    for group in manifest["groups"]:
        key = f'{group["sensor_device"]}::{group["estimator_version"]}::{group["motion_regime"]}'
        noise = dispatch_orientation_noise_bound(orientation, group["sensor_device"], group["estimator_version"], group["motion_regime"])
        jerk_bound = dispatch_integer_angular_jerk_bound(jerk, group["embodiment"], group["motion_regime"])
        safety[key] = {
            "status": "supported" if noise["orientation_noise_bound_rad"] is not None and jerk_bound["angular_jerk_bound"] is not None else "abstained_unsupported_group",
            "embodiment": group["embodiment"], "reference_provenance": group["reference_provenance"],
            "orientation_noise_bound_rad": noise["orientation_noise_bound_rad"],
            "angular_jerk_bound": jerk_bound["angular_jerk_bound"],
        }
    monitor = initialize_coverage_drift_monitor(orientation["calibration_id"], **drift)
    ledger = initialize_delayed_label_ledger(
        orientation["calibration_id"], minimum_label_completion=labels["minimum_label_completion"], **drift
    )
    sections = {
        "orientation_calibration": _jsonable(orientation), "orientation_coverage": _jsonable(orientation_coverage),
        "jerk_episode_reports": calibration_reports + evaluation_reports,
        "jerk_calibration": _jsonable(jerk), "jerk_coverage": _jsonable(jerk_coverage),
        "safety_parameters": safety, "coverage_monitor_initial_state": _jsonable(monitor),
        "delayed_label_ledger_initial_state": _jsonable(ledger),
    }
    hashes = {name: hashlib.sha256(canonical(value)).hexdigest() for name, value in sorted(sections.items())}
    bundle = {
        "schema_version": "worldmodel-no-code-calibration-bundle/1.0",
        "manifest": manifest, "manifest_sha256": hashlib.sha256(canonical(manifest)).hexdigest(),
        "input_sha256": {
            name: hashlib.sha256(canonical(sorted(
                _jsonable(value),
                key=lambda item: item.get("pair_id", item.get("episode_id", "")) if isinstance(item, dict) else "",
            ))).hexdigest()
            for name, value in sorted(inputs.items())
        },
        "sections": sections, "section_sha256": hashes,
        "claim_boundaries": manifest["claim_boundaries"],
        "status": {"compiled": True, "training_started": False, "proposal_only": True, **_authority()},
    }
    bundle["bundle_id"] = hashlib.sha256(canonical(bundle)).hexdigest()
    return bundle


def verify_no_code_calibration_bundle(bundle):
    if not isinstance(bundle, Mapping) or bundle.get("schema_version") != "worldmodel-no-code-calibration-bundle/1.0":
        raise ContractValidationError("no-code calibration bundle differs")
    for name, value in bundle.get("sections", {}).items():
        if bundle.get("section_sha256", {}).get(name) != hashlib.sha256(canonical(value)).hexdigest():
            raise ContractValidationError("no-code calibration bundle section tampered")
    without = {key: value for key, value in bundle.items() if key != "bundle_id"}
    if bundle.get("bundle_id") != hashlib.sha256(canonical(without)).hexdigest():
        raise ContractValidationError("no-code calibration bundle identity differs")
    return json.loads(json.dumps(bundle))


def compile_no_code_calibration_bundle_file(manifest, inputs, output_path):
    bundle = compile_no_code_calibration_bundle(manifest, inputs)
    output = Path(output_path).resolve()
    if output.exists():
        raise ContractValidationError("no-code calibration output exists; overwrite disabled")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.name + ".tmp")
    if temporary.exists():
        raise ContractValidationError("no-code calibration temporary output exists")
    temporary.write_bytes(canonical(bundle))
    temporary.replace(output)
    return bundle


__all__ = ["compile_no_code_calibration_bundle", "compile_no_code_calibration_bundle_file", "verify_no_code_calibration_bundle"]
