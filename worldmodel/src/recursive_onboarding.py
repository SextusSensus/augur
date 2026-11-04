"""Validate dataset/embodiment compatibility and estimate a run without training."""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Mapping

from .contracts import ContractValidationError

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "worldmodel-recursive-onboarding-project/1.0"
REQUIRED_DATA_FIELDS = {
    "robot_position_m", "object_position_m", "object_velocity_m_s",
    "action_vector_m_s", "duration_s", "contact_occurred",
    "normal_impulse_n_s", "mechanism_fingerprint",
}
TRANSITION_DATA_FIELDS = {
    "pre_robot_position_m", "pre_object_position_m", "pre_object_velocity_m_s",
    "action_vector_m_s", "duration_s", "post_robot_position_m",
    "post_object_position_m", "post_object_velocity_m_s", "contact_occurred",
    "normal_impulse_n_s", "mechanism_fingerprint",
}


def canonical(value: Any) -> bytes:
    return (json.dumps(value, separators=(",", ":"), sort_keys=True) + "\n").encode()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ContractValidationError(f"{label} must be an object")
    return value


def exact(value: Mapping[str, Any], fields: set[str], label: str) -> None:
    if set(value) != fields:
        raise ContractValidationError(f"{label} fields differ; missing={sorted(fields-set(value))}, unknown={sorted(set(value)-fields)}")


def validate_project(payload: Mapping[str, Any]) -> dict[str, Any]:
    payload = mapping(payload, "project")
    exact(payload, {"schema_version", "project", "resolved_recipe_plan", "dataset_manifest", "embodiment_manifest", "compute_profile", "action", "export"}, "project")
    if payload["schema_version"] != SCHEMA or payload["action"] != "dry-run":
        raise ContractValidationError("unsupported onboarding schema or non-dry-run action")
    identity = mapping(payload["project"], "project.project")
    exact(identity, {"name", "owner", "purpose"}, "project.project")
    if not isinstance(identity["name"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", identity["name"]):
        raise ContractValidationError("unsafe project name")
    if any(not isinstance(identity[key], str) or not identity[key].strip() for key in ("owner", "purpose")):
        raise ContractValidationError("owner and purpose are required")
    for label in ("resolved_recipe_plan", "dataset_manifest", "embodiment_manifest"):
        artifact = mapping(payload[label], label); exact(artifact, {"path", "sha256"}, label)
        if not isinstance(artifact["path"], str) or not artifact["path"] or not isinstance(artifact["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", artifact["sha256"]):
            raise ContractValidationError(f"{label} artifact identity is invalid")
    if payload["compute_profile"] not in {"cpu", "single-gpu", "multi-gpu"}:
        raise ContractValidationError("unknown compute profile")
    export = mapping(payload["export"], "export"); exact(export, {"directory", "overwrite"}, "export")
    if not isinstance(export["directory"], str) or not export["directory"] or export["overwrite"] is not False:
        raise ContractValidationError("export must be a non-overwriting relative directory")
    return json.loads(json.dumps(payload))


def resolve(project_path: Path, artifact: Mapping[str, str]) -> Path:
    value = Path(artifact["path"])
    path = value.resolve() if value.is_absolute() else (project_path.parent / value).resolve()
    if not path.is_file() or sha(path) != artifact["sha256"]:
        raise ContractValidationError("artifact missing or checksum mismatch")
    return path


def output_path(project_path: Path, relative: str) -> Path:
    value = Path(relative)
    if value.is_absolute():
        raise ContractValidationError("export path must be relative")
    result = (project_path.parent / value).resolve(); root = ROOT.resolve()
    if result != root and root not in result.parents:
        raise ContractValidationError("export path escapes workspace")
    return result


def validate_dataset(dataset: Mapping[str, Any]) -> dict[str, Any]:
    dataset = mapping(dataset, "dataset manifest")
    schema_version = dataset["schema_version"]
    if schema_version not in {"worldmodel-recursive-dataset-manifest/1.0", "worldmodel-recursive-dataset-manifest/1.1", "worldmodel-recursive-dataset-manifest/1.2", "worldmodel-recursive-dataset-manifest/1.3", "worldmodel-recursive-dataset-manifest/1.4", "worldmodel-recursive-dataset-manifest/1.5"}:
        raise ContractValidationError("unsupported dataset manifest")
    manifest_fields = {"schema_version", "dataset", "contract", "required_fields", "roles", "coverage", "artifacts"}
    if schema_version.endswith(("/1.2", "/1.3", "/1.4", "/1.5")):manifest_fields.add("record_schema")
    if schema_version.endswith("/1.3"):manifest_fields.add("trajectory_contract")
    if schema_version.endswith("/1.4"):manifest_fields.update({"trajectory_contract", "split_contract"})
    if schema_version.endswith("/1.5"):manifest_fields.update({"trajectory_contract", "split_contract", "measurement_resolution", "near_duplicate_contract"})
    exact(dataset, manifest_fields, "dataset manifest")
    expected_record_schema = "worldmodel-canonical-grouped-physical-transition/1.0" if schema_version.endswith(("/1.4", "/1.5")) else "worldmodel-canonical-physical-transition/1.0"
    if schema_version.endswith(("/1.2", "/1.3", "/1.4", "/1.5")) and dataset["record_schema"] != expected_record_schema:
        raise ContractValidationError("unsupported canonical transition record schema")
    if schema_version.endswith(("/1.3", "/1.4", "/1.5")):
        trajectory = mapping(dataset["trajectory_contract"], "trajectory contract")
        exact(trajectory, {"depth_start", "depth_end", "ordering", "continuity", "invariant_fields"}, "trajectory contract")
        if trajectory != {"depth_start": 1, "depth_end": 9, "ordering": "strict-contiguous", "continuity": "exact-post-to-next-pre", "invariant_fields": ["role", "mechanism_fingerprint"]}:
            raise ContractValidationError("unsupported trajectory continuity contract")
    if schema_version.endswith(("/1.4", "/1.5")):
        split = mapping(dataset["split_contract"], "causal split contract")
        exact(split, {"group_field", "group_isolation", "initial_state_signature", "trajectory_digest", "prohibited_cross_role"}, "causal split contract")
        if split != {"group_field": "causal_group_id", "group_isolation": "exclusive-role", "initial_state_signature": "sha256-canonical-pre-state-mechanism", "trajectory_digest": "sha256-identity-free-canonical-program", "prohibited_cross_role": ["causal_group_id", "initial_state_signature", "trajectory_digest"]}:
            raise ContractValidationError("unsupported causal split isolation contract")
    if schema_version.endswith("/1.5"):
        resolution = mapping(dataset["measurement_resolution"], "measurement resolution")
        exact(resolution, {"position_m", "velocity_m_s", "action_m_s", "time_s", "impulse_n_s"}, "measurement resolution")
        if not all(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)) and value > 0 for value in resolution.values()):
            raise ContractValidationError("measurement resolutions must be finite positive quantities")
        near = mapping(dataset["near_duplicate_contract"], "near-duplicate contract")
        exact(near, {"comparison_scope", "initial_state_metric", "trajectory_metric", "exclusion_threshold_resolution_units", "categorical_mismatch"}, "near-duplicate contract")
        if near != {"comparison_scope": "cross-role-same-mechanism", "initial_state_metric": "maximum-component-normalized-linf", "trajectory_metric": "maximum-component-normalized-linf", "exclusion_threshold_resolution_units": 1.0, "categorical_mismatch": "infinite-distance"}:
            raise ContractValidationError("unsupported resolution-grounded near-duplicate contract")
    identity = mapping(dataset["dataset"], "dataset identity")
    exact(identity, {"id", "version", "producer", "license", "source_kind"}, "dataset identity")
    if any(not isinstance(identity[key], str) or not identity[key].strip() for key in identity):
        raise ContractValidationError("complete dataset provenance and license are required")
    contract = mapping(dataset["contract"], "dataset contract")
    expected_contract = {"state_schema": "structured-planar-physical-state/1.0", "action_schema": "cartesian-velocity-action/1.0", "frame": "world", "length_unit": "m", "velocity_unit": "m/s", "time_unit": "s", "impulse_unit": "N*s", "control_dt_s": 0.2}
    if dict(contract) != expected_contract:
        raise ContractValidationError("dataset units, frame, timing, or action schema are incompatible")
    expected_fields = TRANSITION_DATA_FIELDS if schema_version.endswith(("/1.2", "/1.3", "/1.4", "/1.5")) else REQUIRED_DATA_FIELDS
    if set(dataset["required_fields"]) != expected_fields or len(dataset["required_fields"]) != len(expected_fields):
        raise ContractValidationError("dataset physical fields are incomplete or duplicated")
    roles = mapping(dataset["roles"], "dataset roles"); exact(roles, {"fit_observational", "fit_on_policy", "calibration", "test"}, "dataset roles")
    if not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in roles.values()) or min(roles["fit_observational"], roles["fit_on_policy"], roles["calibration"]) == 0:
        raise ContractValidationError("positive disjoint fit and calibration roles are required")
    coverage = mapping(dataset["coverage"], "coverage")
    expected_coverage = {"programs", "distinct_actions", "mechanism_settings", "branch_depths", "contact_records", "noncontact_records", "maximum_abs_position_m", "maximum_object_speed_m_s"}
    exact(coverage, expected_coverage, "coverage")
    if coverage["distinct_actions"] < 5 or coverage["mechanism_settings"] < 2 or coverage["branch_depths"] != list(range(1, 10)):
        raise ContractValidationError("insufficient action, mechanism, or recursive-depth coverage")
    if coverage["contact_records"] <= 0 or coverage["noncontact_records"] <= 0:
        raise ContractValidationError("both contact regimes are required")
    artifacts = dataset["artifacts"]
    if not isinstance(artifacts, list) or len(artifacts) < 2 or len({x.get("role") for x in artifacts if isinstance(x, Mapping)}) != len(artifacts):
        raise ContractValidationError("distinct role artifacts are required")
    portable = schema_version.endswith(("/1.1", "/1.2", "/1.3", "/1.4", "/1.5"))
    artifact_fields = {"role", "sha256", "path"} if portable else {"role", "sha256"}
    for artifact in artifacts:
        if set(artifact) != artifact_fields or not isinstance(artifact.get("role"), str) or not re.fullmatch(r"[0-9a-f]{64}", artifact["sha256"]):
            raise ContractValidationError("dataset artifact identity is invalid")
        if "path" in artifact and (not isinstance(artifact["path"], str) or not artifact["path"] or Path(artifact["path"]).is_absolute()):
            raise ContractValidationError("portable dataset artifact path must be relative")
    if portable and {x["role"] for x in artifacts} != {key for key, count in roles.items() if count > 0}:
        raise ContractValidationError("portable dataset artifacts must cover every nonempty role")
    return json.loads(json.dumps(dataset))


def validate_embodiment(value: Mapping[str, Any], dataset: Mapping[str, Any]) -> dict[str, Any]:
    value = mapping(value, "embodiment manifest")
    exact(value, {"schema_version", "embodiment", "state_interface", "action_interface", "limits", "adapter", "hardware_status"}, "embodiment manifest")
    if value["schema_version"] != "worldmodel-recursive-embodiment-manifest/1.0":
        raise ContractValidationError("unsupported embodiment manifest")
    action = mapping(value["action_interface"], "action interface")
    expected = {"control_mode": "cartesian_velocity", "frame": "world", "velocity_unit": "m/s", "duration_unit": "s"}
    if any(action.get(k) != v for k, v in expected.items()) or not math.isclose(action.get("control_hz", 0), 5.0):
        raise ContractValidationError("embodiment action mode, frame, units, or timing are incompatible")
    state = mapping(value["state_interface"], "state interface")
    if state.get("frame") != "world" or state.get("position_unit") != "m" or state.get("velocity_unit") != "m/s" or not {"robot_position_m", "object_position_m", "object_velocity_m_s", "contact_occurred", "normal_impulse_n_s"} <= set(state.get("required_fields", [])):
        raise ContractValidationError("embodiment state interface is incompatible")
    limits = mapping(value["limits"], "limits")
    coverage = dataset["coverage"]
    if coverage["maximum_abs_position_m"] > limits.get("workspace_half_extent_m", -1) or coverage["maximum_object_speed_m_s"] > limits.get("maximum_object_speed_m_s", -1) or coverage["maximum_object_speed_m_s"] > action.get("maximum_speed_m_s", -1):
        raise ContractValidationError("dataset exceeds embodiment workspace or speed limits")
    adapter = mapping(value["adapter"], "adapter")
    if adapter.get("contains_planning_logic") is not False or adapter.get("contains_world_dynamics") is not False:
        raise ContractValidationError("adapter must not hide planning or world dynamics")
    hardware = mapping(value["hardware_status"], "hardware status")
    if hardware.get("independent_safety_controller_required") is not True:
        raise ContractValidationError("independent safety controller requirement cannot be disabled")
    return json.loads(json.dumps(value))


def estimate(dataset: Mapping[str, Any], profile: str) -> dict[str, Any]:
    roles = dataset["roles"]; fit = roles["fit_observational"] + roles["fit_on_policy"]; total = sum(roles.values())
    specs = {"cpu": (256, 0.08), "single-gpu": (2048, 0.012), "multi-gpu": (8192, 0.006)}
    batch, seconds_per_step = specs[profile]; epochs = 50
    steps = math.ceil(fit / batch) * epochs; seconds = steps * seconds_per_step
    return {
        "estimate_status": "heuristic-not-benchmarked-on-user-hardware",
        "records_total": total,
        "records_fit": fit,
        "records_calibration": roles["calibration"],
        "batch_size": batch,
        "nominal_epochs": epochs,
        "optimizer_steps": steps,
        "estimated_duration_seconds": round(seconds, 1),
        "estimated_duration_range_seconds": [round(seconds * 0.5, 1), round(seconds * 2.0, 1)],
        "estimated_raw_numeric_bytes": total * 512,
        "estimated_peak_working_set_bytes": total * 512 * 4,
    }


def dry_run(project_path: Path) -> dict[str, Any]:
    project_path = project_path.resolve()
    try: project = validate_project(json.loads(project_path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError) as exc: raise ContractValidationError("onboarding project is unreadable") from exc
    plan_path = resolve(project_path, project["resolved_recipe_plan"]); dataset_path = resolve(project_path, project["dataset_manifest"]); embodiment_path = resolve(project_path, project["embodiment_manifest"])
    plan = json.loads(plan_path.read_text()); dataset = validate_dataset(json.loads(dataset_path.read_text())); embodiment = validate_embodiment(json.loads(embodiment_path.read_text()), dataset)
    if plan.get("status", {}).get("trained") is not False or plan.get("recipe", {}).get("id") != "recursive-physical-transition":
        raise ContractValidationError("resolved recipe plan is incompatible or already trained")
    output = output_path(project_path, project["export"]["directory"])
    if output.exists(): raise ContractValidationError("export directory already exists; overwrite disabled")
    report = {
        "schema_version": "worldmodel-recursive-onboarding-report/1.0",
        "project": project["project"],
        "recipe_run_id": plan["run_id"],
        "input_hashes": {"resolved_recipe_plan": sha(plan_path), "dataset_manifest": sha(dataset_path), "embodiment_manifest": sha(embodiment_path)},
        "compatibility": {"schema": True, "units": True, "frame": True, "timing": True, "action_interface": True, "state_interface": True, "coverage": True, "limits": True, "adapter_separation": True},
        "coverage": dataset["coverage"],
        "compute": estimate(dataset, project["compute_profile"]),
        "status": {"onboarded": True, "dry_run_complete": True, "trained": False, "evaluated": False, "simulation_eligible": False, "hardware_approved": False},
    }
    report["onboarding_id"] = hashlib.sha256(canonical(report)).hexdigest()[:16]
    output.mkdir(parents=True); (output / "onboarding_report.json").write_bytes(canonical(report)); (output / "status.json").write_bytes(canonical(report["status"]))
    manifest = {"schema_version": "worldmodel-onboarding-dry-run-manifest/1.0", "files": {name: sha(output / name) for name in ("onboarding_report.json", "status.json")}}
    (output / "artifact_manifest.json").write_bytes(canonical(manifest))
    return {"onboarding_id": report["onboarding_id"], "output": str(output), "status": report["status"], "compute": report["compute"]}


__all__ = ["dry_run", "validate_dataset", "validate_embodiment", "validate_project"]
