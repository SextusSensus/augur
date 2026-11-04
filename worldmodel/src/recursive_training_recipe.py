"""Resolve a leakage-safe recursive training plan without fitting weights."""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Mapping

from .contracts import ContractValidationError

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_VERSION = "worldmodel-recursive-training-project/1.0"
RECIPE_ID = "recursive-physical-transition"
RECIPE_VERSION = "1.0.0"
RECIPE_MODE = "source-on-policy-repair"
RECIPE_PATH = ROOT / "recipes" / "recursive_physical_transition_v1.json"
RESERVED_FRICTIONS = [0.1675, 0.1975, 0.2175, 0.2375]


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, separators=(",", ":"), sort_keys=True) + "\n").encode()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ContractValidationError(f"{label} must be an object")
    return value


def _exact_fields(value: Mapping[str, Any], fields: set[str], label: str) -> None:
    missing, unknown = sorted(fields - set(value)), sorted(set(value) - fields)
    if missing or unknown:
        raise ContractValidationError(f"{label} fields invalid; missing={missing}, unknown={unknown}")


def validate_project(payload: Mapping[str, Any]) -> dict[str, Any]:
    payload = _mapping(payload, "project")
    _exact_fields(payload, {"schema_version", "project", "recipe", "inputs", "execution", "export"}, "project")
    if payload["schema_version"] != SCHEMA_VERSION:
        raise ContractValidationError("unsupported recursive training project schema")
    identity = _mapping(payload["project"], "project.project")
    _exact_fields(identity, {"name", "owner", "purpose"}, "project.project")
    if not isinstance(identity["name"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", identity["name"]):
        raise ContractValidationError("project.name must be a safe 1-64 character identifier")
    for key, maximum in (("owner", 128), ("purpose", 256)):
        if not isinstance(identity[key], str) or not identity[key].strip() or len(identity[key]) > maximum:
            raise ContractValidationError(f"project.{key} must be a non-empty string of at most {maximum} characters")
    recipe = _mapping(payload["recipe"], "project.recipe")
    _exact_fields(recipe, {"id", "version", "mode"}, "project.recipe")
    if dict(recipe) != {"id": RECIPE_ID, "version": RECIPE_VERSION, "mode": RECIPE_MODE}:
        raise ContractValidationError("unsupported recursive training recipe")
    inputs = _mapping(payload["inputs"], "project.inputs")
    required_inputs = {"round144_population", "round145_manifest", "round146_checkpoint", "round149_population", "round149_evidence"}
    _exact_fields(inputs, required_inputs, "project.inputs")
    for name, artifact in inputs.items():
        artifact = _mapping(artifact, f"project.inputs.{name}")
        _exact_fields(artifact, {"path", "sha256"}, f"project.inputs.{name}")
        if not isinstance(artifact["path"], str) or not artifact["path"]:
            raise ContractValidationError(f"{name}.path must be non-empty")
        if not isinstance(artifact["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", artifact["sha256"]):
            raise ContractValidationError(f"{name}.sha256 must be lowercase SHA-256")
    execution = _mapping(payload["execution"], "project.execution")
    _exact_fields(execution, {"action", "compute_profile", "random_seeds"}, "project.execution")
    if execution["action"] != "resolve-only":
        raise ContractValidationError("Round 150 permits resolve-only; training is disabled")
    if execution["compute_profile"] not in {"cpu", "single-gpu", "multi-gpu"}:
        raise ContractValidationError("unsupported compute profile")
    seeds = execution["random_seeds"]
    if not isinstance(seeds, list) or len(seeds) < 2 or len(set(seeds)) != len(seeds) or not all(isinstance(x, int) and not isinstance(x, bool) and x >= 0 for x in seeds):
        raise ContractValidationError("at least two unique nonnegative integer seeds are required")
    export = _mapping(payload["export"], "project.export")
    _exact_fields(export, {"directory", "overwrite"}, "project.export")
    if not isinstance(export["directory"], str) or not export["directory"] or export["overwrite"] is not False:
        raise ContractValidationError("export.directory is required and overwrite must be false")
    return json.loads(json.dumps(payload))


def _resolve_input(project_path: Path, relative: str) -> Path:
    path = Path(relative)
    return path.resolve() if path.is_absolute() else (project_path.parent / path).resolve()


def _resolve_output(project_path: Path, relative: str) -> Path:
    path = Path(relative)
    if path.is_absolute():
        raise ContractValidationError("export.directory must be relative")
    output = (project_path.parent / path).resolve()
    allowed = ROOT.resolve()
    if output != allowed and allowed not in output.parents:
        raise ContractValidationError("export.directory escapes the worldmodel workspace")
    return output


def _artifact_report(project_path: Path, inputs: Mapping[str, Any]) -> dict[str, Any]:
    report = {}
    for name, artifact in sorted(inputs.items()):
        path = _resolve_input(project_path, artifact["path"])
        if not path.is_file():
            raise ContractValidationError(f"input artifact is missing: {name}")
        actual = sha(path)
        if actual != artifact["sha256"]:
            raise ContractValidationError(f"input artifact hash mismatch: {name}")
        report[name] = {"sha256": actual, "bytes": path.stat().st_size}
    return report


def resolve_training_plan(project_path: Path) -> dict[str, Any]:
    project_path = project_path.resolve()
    try:
        project = validate_project(json.loads(project_path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("training project is not readable valid JSON") from exc
    output = _resolve_output(project_path, project["export"]["directory"])
    if output.exists():
        raise ContractValidationError("export directory already exists; overwrite is disabled")
    artifacts = _artifact_report(project_path, project["inputs"])
    evidence_path = _resolve_input(project_path, project["inputs"]["round149_evidence"]["path"])
    manifest_path = _resolve_input(project_path, project["inputs"]["round145_manifest"]["path"])
    evidence, roles = json.loads(evidence_path.read_text()), json.loads(manifest_path.read_text())
    if evidence.get("passed") is not True or not all(evidence.get("gates", {}).values()):
        raise ContractValidationError("Round 149 evidence is not accepted")
    if evidence.get("population", {}).get("interventions") != 87480 or evidence["population"].get("source_programs") != 9720:
        raise ContractValidationError("Round 149 evidence population is incompatible")
    if any(evidence.get("audit", {}).get(key) != 0 for key in ("model_training_reads", "calibration_target_reads", "opened_transfer_target_reads", "future_reserved_target_reads", "goal_reads", "controller_executions")):
        raise ContractValidationError("Round 149 evidence violates isolation")
    expected_roles = {
        "0": {"fit": [0.15, 0.185, 0.195, 0.22, 0.25], "calibration": [0.18, 0.19, 0.2, 0.23]},
        "1": {"fit": [0.15, 0.19, 0.215, 0.25], "calibration": [0.185, 0.2, 0.235]},
    }
    if roles.get("roles") != expected_roles or roles.get("source_population_sha256") != artifacts["round144_population"]["sha256"]:
        raise ContractValidationError("Round 145 role isolation is incompatible")
    if any(friction in evidence["population"]["frictions"] for friction in RESERVED_FRICTIONS):
        raise ContractValidationError("future reserved mechanisms were opened")
    recipe = json.loads(RECIPE_PATH.read_text(encoding="utf-8"))
    scientific = {
        "schema_version": "worldmodel-resolved-recursive-training-plan/1.0",
        "project": project["project"],
        "recipe": recipe,
        "input_artifacts": artifacts,
        "data_roles": {
            "fit_observational_programs": 9720,
            "fit_observational_transitions": 97200,
            "fit_on_policy_interventions": 87480,
            "calibration_programs": 7560,
            "calibration_transitions": 75600,
            "future_reserved_frictions": RESERVED_FRICTIONS,
        },
        "execution": project["execution"],
        "status": {
            "resolved": True,
            "validated": True,
            "trained": False,
            "evaluated": False,
            "simulation_eligible": False,
            "hardware_approved": False,
        },
    }
    run_id = hashlib.sha256(canonical_bytes(scientific)).hexdigest()[:16]
    plan = {**scientific, "run_id": run_id}
    files = {
        "resolved_training_plan.json": plan,
        "validation_report.json": {
            "schema_version": "worldmodel-recursive-plan-validation/1.0",
            "run_id": run_id,
            "artifact_hashes_verified": True,
            "fit_calibration_disjoint": True,
            "opened_transfer_reads": 0,
            "future_reserved_reads": 0,
            "training_calls": 0,
        },
        "status.json": plan["status"],
    }
    output.mkdir(parents=True)
    for relative, value in files.items():
        (output / relative).write_bytes(canonical_bytes(value))
    manifest = {
        "schema_version": "worldmodel-resolved-plan-manifest/1.0",
        "files": {name: sha(output / name) for name in sorted(files)},
    }
    (output / "artifact_manifest.json").write_bytes(canonical_bytes(manifest))
    return {"run_id": run_id, "output": str(output), "status": plan["status"], "artifact_count": 4}


__all__ = ["resolve_training_plan", "validate_project"]
