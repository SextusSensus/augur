"""Guided, configuration-generating onboarding for supported world models."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any, Mapping

from .contracts import ContractValidationError
from .lerobot_adapter import load_pinned_transitions, source_from_config
from .vector_dynamics import canonical_json, evaluate, persistence_metrics, select_model


PROJECT_SCHEMA_VERSION = "worldmodel-onboarding-project/1.0"
TEMPLATE_ID = "lerobot-pusht-keypoints-v1"
RECIPE_ID = "structured-vector-residual-ridge"
RECIPE_VERSION = "1.0.0"
RIDGE_CANDIDATES = [0.000001, 0.0001, 0.01, 1.0, 100.0]
LIMITS = [
    "simulated data only",
    "one task and one embodiment",
    "source-native coordinates; no SI-unit claim",
    "one-step environment-keypoint prediction",
    "no closed-loop control claim",
    "no collision, force, real-robot, or hardware approval",
]
SOURCE = {
    "dataset_id": "lerobot/pusht_keypoints",
    "revision": "ace8c161a68bc025c21a5f29f85b86a9a2c5e64b",
    "relative_path": "data/chunk-000/file-000.parquet",
    "url": "https://huggingface.co/datasets/lerobot/pusht_keypoints/resolve/ace8c161a68bc025c21a5f29f85b86a9a2c5e64b/data/chunk-000/file-000.parquet",
    "sha256": "8b4d978eeeb99254ddead01e79ee70d95a0416e27438ca9438c89a1682598ae0",
    "license": "Apache-2.0",
    "expected_bytes": 1979773,
    "expected_episodes": 206,
    "expected_frames": 25650,
    "fps": 10.0,
}


def catalog() -> dict[str, Any]:
    return {
        "schema_version": "worldmodel-template-catalog/1.0",
        "templates": [{
            "id": TEMPLATE_ID,
            "title": "LeRobot Push-T structured keypoint dynamics",
            "dataset_id": SOURCE["dataset_id"],
            "license": SOURCE["license"],
            "modality": "structured vectors only",
            "visual_input_required": False,
            "recipe": f"{RECIPE_ID}@{RECIPE_VERSION}",
            "limitations": LIMITS,
        }],
    }


def _reject_unknown(value: Mapping[str, Any], allowed: set[str], label: str) -> None:
    unknown = sorted(set(value) - allowed)
    if unknown:
        raise ContractValidationError(f"{label} contains unsupported fields: {unknown}")


def _safe_relative(root: Path, relative: str, label: str) -> Path:
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ContractValidationError(f"{label} must be a relative project path")
    root = root.resolve()
    result = (root / relative).resolve()
    if result != root and root not in result.parents:
        raise ContractValidationError(f"{label} escapes the project directory")
    return result


def validate_project_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise ContractValidationError("project must be a JSON object")
    _reject_unknown(payload, {"schema_version", "project", "template", "source", "recipe", "paths"}, "project")
    if payload.get("schema_version") != PROJECT_SCHEMA_VERSION:
        raise ContractValidationError("unsupported onboarding project schema")
    identity = payload.get("project")
    recipe = payload.get("recipe")
    paths = payload.get("paths")
    for value, label in ((identity, "project.project"), (recipe, "project.recipe"), (paths, "project.paths")):
        if not isinstance(value, Mapping):
            raise ContractValidationError(f"{label} must be an object")
    _reject_unknown(identity, {"name", "owner"}, "project.project")
    name, owner = identity.get("name"), identity.get("owner")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
        raise ContractValidationError("project name must be a safe 1-64 character identifier")
    if not isinstance(owner, str) or not owner.strip() or len(owner) > 128:
        raise ContractValidationError("project owner must be a non-empty string of at most 128 characters")
    if payload.get("template") != TEMPLATE_ID:
        raise ContractValidationError("unknown or unsupported onboarding template")
    source_from_config(payload.get("source") if isinstance(payload.get("source"), Mapping) else {})
    if dict(payload["source"]) != SOURCE:
        raise ContractValidationError("project source differs from the pinned template")
    _reject_unknown(recipe, {"id", "version", "ridge_candidates", "dynamic_threshold_native"}, "project.recipe")
    expected_recipe = {
        "id": RECIPE_ID, "version": RECIPE_VERSION,
        "ridge_candidates": RIDGE_CANDIDATES, "dynamic_threshold_native": 1e-6,
    }
    if dict(recipe) != expected_recipe:
        raise ContractValidationError("unsupported scientific recipe or override")
    if dict(paths) != {"cache": ".cache/lerobot-pusht-keypoints.parquet", "package": "package"}:
        raise ContractValidationError("project paths differ from the safe template")
    return json.loads(json.dumps(payload))


def create_project(directory: Path, *, name: str, owner: str, template: str = TEMPLATE_ID) -> dict[str, Any]:
    if template != TEMPLATE_ID:
        raise ContractValidationError("unknown or unsupported onboarding template")
    payload = {
        "schema_version": PROJECT_SCHEMA_VERSION,
        "project": {"name": name, "owner": owner},
        "template": template,
        "source": SOURCE,
        "recipe": {
            "id": RECIPE_ID, "version": RECIPE_VERSION,
            "ridge_candidates": RIDGE_CANDIDATES, "dynamic_threshold_native": 1e-6,
        },
        "paths": {"cache": ".cache/lerobot-pusht-keypoints.parquet", "package": "package"},
    }
    validate_project_payload(payload)
    directory = directory.resolve()
    if directory.exists():
        raise ContractValidationError("project directory already exists; overwrite is disabled")
    directory.mkdir(parents=True)
    (directory / "project.json").write_bytes(canonical_json(payload))
    return {"status": "created", "project_file": str(directory / "project.json"), "template": template, "limitations": LIMITS}


def load_project(project_file: Path) -> tuple[Path, dict[str, Any]]:
    project_file = project_file.resolve()
    if project_file.name != "project.json" or not project_file.is_file():
        raise ContractValidationError("project file must be an existing project.json")
    try:
        payload = json.loads(project_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("project file is not valid readable JSON") from exc
    payload = validate_project_payload(payload)
    _safe_relative(project_file.parent, payload["paths"]["cache"], "cache path")
    _safe_relative(project_file.parent, payload["paths"]["package"], "package path")
    return project_file.parent, payload


def validate_project(project_file: Path) -> dict[str, Any]:
    root, payload = load_project(project_file)
    cache = _safe_relative(root, payload["paths"]["cache"], "cache path")
    _, report = load_pinned_transitions(source_from_config(payload["source"]), cache)
    result = {
        "status": "validated",
        "project": payload["project"],
        "template": payload["template"],
        "dataset": report,
        "limitations": LIMITS,
        "next_command": f"train --project {root / 'project.json'}",
    }
    state = root / ".worldmodel" / "validation.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_bytes(canonical_json(result))
    return result


def _manifest(directory: Path) -> dict[str, Any]:
    files = {}
    for path in sorted(item for item in directory.rglob("*") if item.is_file() and item.name != "artifact_manifest.json"):
        files[path.relative_to(directory).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"schema_version": "worldmodel-onboarding-package-manifest/1.0", "files": files}


def train_project(project_file: Path) -> dict[str, Any]:
    root, payload = load_project(project_file)
    package = _safe_relative(root, payload["paths"]["package"], "package path")
    if package.exists():
        raise ContractValidationError("package already exists; overwrite is disabled")
    cache = _safe_relative(root, payload["paths"]["cache"], "cache path")
    transitions, validation = load_pinned_transitions(source_from_config(payload["source"]), cache)
    train = transitions.subset("train")
    val = transitions.subset("validation")
    test = transitions.subset("test")
    candidates = payload["recipe"]["ridge_candidates"]
    conditioned, conditioned_trace = select_model(train, val, use_action=True, ridge_candidates=candidates)
    ablated, ablated_trace = select_model(train, val, use_action=False, ridge_candidates=candidates)
    metrics = {
        "persistence": persistence_metrics(test),
        "action_ablated": evaluate(ablated, test),
        "action_conditioned": evaluate(conditioned, test),
        "selection": {"action_ablated": ablated_trace, "action_conditioned": conditioned_trace},
    }
    c, a, p = metrics["action_conditioned"], metrics["action_ablated"], metrics["persistence"]
    gates = {
        "all_transition_prediction": c["all_rmse_native"] <= min(a["all_rmse_native"], p["all_rmse_native"]),
        "dynamic_transition_prediction": c["dynamic_rmse_native"] < min(a["dynamic_rmse_native"], p["dynamic_rmse_native"]),
        "reasoning_only": validation["visual_fields_read"] == [],
        "source_identity": validation["source_sha256"] == SOURCE["sha256"],
        "split_isolation": validation["split_episode_counts"] == {"train": 144, "validation": 31, "test": 31},
    }
    accepted = all(gates.values())
    scientific_identity = {
        "template": payload["template"], "source_sha256": SOURCE["sha256"],
        "recipe": payload["recipe"], "model": conditioned.to_dict(),
    }
    run_id = hashlib.sha256(canonical_json(scientific_identity)).hexdigest()[:16]
    temporary = root / ".worldmodel-package-partial"
    if temporary.exists():
        shutil.rmtree(temporary)
    try:
        for relative, content in {
            "configuration/resolved_project.json": payload,
            "model/weights.json": conditioned.to_dict(),
            "evidence/dataset_validation.json": validation,
            "evidence/evaluation.json": {"metrics": metrics, "gates": gates, "accepted": accepted},
            "status.json": {
                "run_id": run_id, "created": True, "validated": True,
                "trained": True, "evaluated": True,
                "simulation_eligible": accepted, "hardware_approved": False,
                "limitations": LIMITS,
            },
        }.items():
            path = temporary / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(canonical_json(content))
        model_card = (
            "# Model Card\n\n"
            f"Run: `{run_id}`  \nTemplate: `{TEMPLATE_ID}`  \n"
            f"Source: `{SOURCE['dataset_id']}@{SOURCE['revision']}`  \n"
            f"Accepted for supported simulation use: `{str(accepted).lower()}`  \n"
            "Hardware approved: `false`\n\n## Limitations\n\n"
            + "\n".join(f"- {item}" for item in LIMITS) + "\n"
        )
        integration = (
            "# Integration\n\nLoad `model/weights.json` and provide the exact structured vector contract. "
            "Verify `artifact_manifest.json` before use. This package is not hardware approved.\n"
        )
        (temporary / "MODEL_CARD.md").write_text(model_card, encoding="utf-8")
        (temporary / "INTEGRATION.md").write_text(integration, encoding="utf-8")
        (temporary / "artifact_manifest.json").write_bytes(canonical_json(_manifest(temporary)))
        temporary.replace(package)
    except Exception:
        if temporary.exists():
            shutil.rmtree(temporary)
        raise
    return inspect_project(project_file)


def inspect_project(project_file: Path) -> dict[str, Any]:
    root, payload = load_project(project_file)
    package = _safe_relative(root, payload["paths"]["package"], "package path")
    status_path, evaluation_path, manifest_path = package / "status.json", package / "evidence" / "evaluation.json", package / "artifact_manifest.json"
    if not all(path.is_file() for path in (status_path, evaluation_path, manifest_path)):
        raise ContractValidationError("training package is incomplete or does not exist")
    status = json.loads(status_path.read_text(encoding="utf-8"))
    evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for relative, expected in manifest.get("files", {}).items():
        path = _safe_relative(package, relative, "manifest artifact")
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ContractValidationError(f"package artifact failed verification: {relative}")
    return {
        "status": status,
        "project": payload["project"],
        "template": payload["template"],
        "source": {key: SOURCE[key] for key in ("dataset_id", "revision", "sha256", "license")},
        "metrics": evaluation["metrics"],
        "gates": evaluation["gates"],
        "package": str(package),
        "artifact_count": len(manifest["files"]),
        "limitations": status["limitations"],
    }


__all__ = [
    "LIMITS", "SOURCE", "TEMPLATE_ID", "catalog", "create_project",
    "inspect_project", "load_project", "train_project", "validate_project",
    "validate_project_payload",
]
