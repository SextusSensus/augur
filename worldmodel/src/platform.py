"""Configuration-driven local training, evaluation, and package export."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from .contracts import ContractValidationError
from .datasets import ReplayDataset, load_dataset
from .learning import _action_vector, _position
from .transfer import (
    EmbodimentResidualModel,
    evaluate_embodiment_model,
    save_embodiment_checkpoint,
    select_embodiment_model,
    steps_for,
)

PLATFORM_VERSION = "0.1.0"
RECIPE_ID = "structured-transfer-residual-ridge"
RECIPE_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class TrainingRunResult:
    run_id: str
    package_directory: Path
    training_completed: bool
    evaluation_completed: bool
    acceptance_passed: bool
    simulation_eligible: bool
    restricted_hardware_eligible: bool
    metrics: Mapping[str, Any]


def _require_mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ContractValidationError(f"{label} must be an object")
    return value


def _reject_unknown(mapping: Mapping[str, Any], allowed: set[str], label: str) -> None:
    unknown = sorted(set(mapping) - allowed)
    if unknown:
        raise ContractValidationError(f"{label} contains unknown fields: {unknown}")


def validate_training_configuration(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and normalize the public Stage-A configuration schema."""
    _reject_unknown(
        payload,
        {"schema_version", "project", "dataset", "recipe", "training", "evaluation", "export"},
        "configuration",
    )
    if payload.get("schema_version") != "worldmodel-training-project/1.0":
        raise ContractValidationError("unsupported training project schema_version")
    project = _require_mapping(payload.get("project"), "project")
    dataset = _require_mapping(payload.get("dataset"), "dataset")
    recipe = _require_mapping(payload.get("recipe"), "recipe")
    training = _require_mapping(payload.get("training"), "training")
    evaluation = _require_mapping(payload.get("evaluation"), "evaluation")
    export = _require_mapping(payload.get("export"), "export")
    _reject_unknown(project, {"name", "purpose", "owner"}, "project")
    _reject_unknown(dataset, {"directory", "source_embodiments", "target_embodiment"}, "dataset")
    _reject_unknown(recipe, {"id", "version", "mode"}, "recipe")
    _reject_unknown(training, {"ridge_candidates"}, "training")
    _reject_unknown(evaluation, {"maximum_target_rmse_m", "maximum_conditioned_ratio", "minimum_interval_coverage", "maximum_action_speed_m_s", "workspace_bounds_m"}, "evaluation")
    _reject_unknown(export, {"directory", "overwrite"}, "export")
    for key in ("name", "purpose", "owner"):
        if not isinstance(project.get(key), str) or not project[key].strip():
            raise ContractValidationError(f"project.{key} must be a non-empty string")
    if recipe != {"id": RECIPE_ID, "version": RECIPE_VERSION, "mode": "from-scratch-compact"}:
        raise ContractValidationError("recipe selection is unsupported or incomplete")
    sources = dataset.get("source_embodiments")
    target = dataset.get("target_embodiment")
    if not isinstance(dataset.get("directory"), str) or not isinstance(sources, list) or len(sources) < 2:
        raise ContractValidationError("dataset directory and at least two source embodiments are required")
    if not all(isinstance(item, str) and item for item in sources) or len(set(sources)) != len(sources) or not isinstance(target, str) or target in sources:
        raise ContractValidationError("source and target embodiments must be distinct identifiers")
    candidates = training.get("ridge_candidates")
    if not isinstance(candidates, list) or not candidates or not all(isinstance(x, (int, float)) and math.isfinite(x) and x >= 0 for x in candidates):
        raise ContractValidationError("training.ridge_candidates must contain finite nonnegative numbers")
    required_metrics = ("maximum_target_rmse_m", "maximum_conditioned_ratio", "minimum_interval_coverage", "maximum_action_speed_m_s")
    if not all(isinstance(evaluation.get(key), (int, float)) and math.isfinite(evaluation[key]) and evaluation[key] >= 0 for key in required_metrics):
        raise ContractValidationError("evaluation thresholds must be finite nonnegative numbers")
    if not 0 <= evaluation["minimum_interval_coverage"] <= 1 or evaluation["maximum_action_speed_m_s"] <= 0:
        raise ContractValidationError("coverage must be in [0,1] and maximum action speed must be positive")
    bounds = evaluation.get("workspace_bounds_m")
    if not isinstance(bounds, list) or len(bounds) != 2 or not all(isinstance(row, list) and len(row) == 2 and all(isinstance(x, (int, float)) and math.isfinite(x) for x in row) for row in bounds):
        raise ContractValidationError("evaluation.workspace_bounds_m must be [[xmin,ymin],[xmax,ymax]]")
    if not (bounds[0][0] < bounds[1][0] and bounds[0][1] < bounds[1][1]):
        raise ContractValidationError("workspace lower bounds must be below upper bounds")
    if not isinstance(export.get("directory"), str) or not export["directory"] or export.get("overwrite") is not False:
        raise ContractValidationError("export.directory is required and overwrite must be false")
    return json.loads(json.dumps(payload))


def validate_training_dataset(replay: ReplayDataset, source_ids: Sequence[str], target_id: str) -> dict[str, Any]:
    manifest = replay.manifest
    if not manifest.license or not manifest.generator or not manifest.record_sha256:
        raise ContractValidationError("dataset license, provenance, and checksum are required")
    split_sets = {name: set(values) for name, values in manifest.split_episode_ids.items()}
    if any(split_sets[a] & split_sets[b] for a, b in (("train", "validation"), ("train", "test"), ("validation", "test"))):
        raise ContractValidationError("dataset episode splits overlap")
    known = {step.embodiment.embodiment_id for step in replay.steps("train") + replay.steps("validation") + replay.steps("test")}
    required = set(source_ids) | {target_id}
    if not required <= known:
        raise ContractValidationError(f"dataset is missing embodiments: {sorted(required - known)}")
    counts: dict[str, dict[str, int]] = {}
    for split in ("train", "validation", "test"):
        counts[split] = {}
        for embodiment in required:
            selected = steps_for(replay, split, (embodiment,))
            if not selected:
                raise ContractValidationError(f"{split} lacks embodiment {embodiment}")
            counts[split][embodiment] = len(selected)
    source_train = steps_for(replay, "train", source_ids)
    commands = {tuple(round(x, 6) for x in _action_vector(step.action)[0]) for step in source_train}
    if len(commands) < 10:
        raise ContractValidationError("training data has insufficient action variation")
    for step in source_train:
        metadata = step.embodiment.metadata
        for field in ("actuator_gain", "payload_ratio"):
            value = metadata.get(field)
            if not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ContractValidationError(f"embodiment metadata lacks valid {field}")
    return {"record_sha256": manifest.record_sha256, "license": manifest.license, "generator": manifest.generator, "split_step_counts": counts, "distinct_source_commands": len(commands)}


def _quantile(values: Sequence[float], level: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil(level * (len(ordered) + 1)) - 1))
    return ordered[index]


def _errors(model: EmbodimentResidualModel, steps: Sequence[Any]) -> list[float]:
    result = []
    for step in steps:
        entity = "object" if step.action.verb == "push_velocity" else "robot"
        result.append(math.dist(model.predict_position(step), _position(step.next_state, entity)))
    return result


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.rstrip() + "\n", encoding="utf-8")


def _artifact_manifest(directory: Path) -> dict[str, Any]:
    files = {}
    for path in sorted(p for p in directory.rglob("*") if p.is_file() and p.name != "artifact_manifest.json"):
        files[path.relative_to(directory).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"schema_version": "worldmodel-package-manifest/1.0", "files": files}


def run_training_project(config_path: Path) -> TrainingRunResult:
    """Execute the supported recipe using only its declarative configuration."""
    config_path = config_path.resolve()
    config = validate_training_configuration(json.loads(config_path.read_text(encoding="utf-8")))
    base = config_path.parent
    dataset_path = (base / config["dataset"]["directory"]).resolve()
    output = (base / config["export"]["directory"]).resolve()
    if output.exists():
        raise ContractValidationError("export directory already exists; overwrite is disabled")
    replay = load_dataset(dataset_path)
    sources = tuple(config["dataset"]["source_embodiments"]); target = config["dataset"]["target_embodiment"]
    validation_report = validate_training_dataset(replay, sources, target)
    train = steps_for(replay, "train", sources); validation = steps_for(replay, "validation", sources); test = steps_for(replay, "test", (target,))
    model, selection_trace = select_embodiment_model(train, validation, conditioned=True, dataset_sha256=replay.manifest.record_sha256, ridge_candidates=config["training"]["ridge_candidates"])
    baseline, baseline_trace = select_embodiment_model(train, validation, conditioned=False, dataset_sha256=replay.manifest.record_sha256, ridge_candidates=config["training"]["ridge_candidates"])
    model_metrics = evaluate_embodiment_model(model, test); baseline_metrics = evaluate_embodiment_model(baseline, test)
    radius = _quantile(_errors(model, validation), 0.9)
    target_errors = _errors(model, test)
    coverage = sum(error <= radius for error in target_errors) / len(target_errors)
    max_speed = max(math.hypot(*_action_vector(step.action)[0]) for split in ("train", "validation", "test") for step in replay.steps(split))
    low, high = config["evaluation"]["workspace_bounds_m"]
    workspace_violations = 0
    for split in ("train", "validation", "test"):
        for step in replay.steps(split):
            for entity in step.next_state.entities:
                if "position" in entity.properties:
                    x, y = entity.properties["position"].value
                    workspace_violations += int(not (low[0] <= x <= high[0] and low[1] <= y <= high[1]))
    ratio = model_metrics["rmse_m"] / baseline_metrics["rmse_m"]
    gates = {
        "target_rmse": model_metrics["rmse_m"] <= config["evaluation"]["maximum_target_rmse_m"],
        "conditioned_baseline_ratio": ratio <= config["evaluation"]["maximum_conditioned_ratio"],
        "interval_coverage": coverage >= config["evaluation"]["minimum_interval_coverage"],
        "action_envelope": max_speed <= config["evaluation"]["maximum_action_speed_m_s"],
        "workspace": workspace_violations == 0,
    }
    accepted = all(gates.values())
    resolved_scientific_config = {key: value for key, value in config.items() if key != "export"}
    identity_config = json.loads(json.dumps(resolved_scientific_config))
    # Artifact locations are operational, not scientific identity. Dataset
    # content lineage is the stable identity across machines and directories.
    identity_config["dataset"]["directory"] = f"sha256:{replay.manifest.record_sha256}"
    run_id = hashlib.sha256(json.dumps(identity_config, sort_keys=True).encode()).hexdigest()[:16]
    training_metadata = {"run_id": run_id, "recipe_id": RECIPE_ID, "recipe_version": RECIPE_VERSION, "train_steps": len(train), "validation_steps": len(validation), "selection_trace": selection_trace}
    save_embodiment_checkpoint(output / "model" / "weights.json", model, training=training_metadata)
    schemas = {
        "observation_schema.json": {"schema": "worldmodel-observation/1.0"},
        "state_schema.json": {"schema": "worldmodel-state/1.0"},
        "action_schema.json": {"schema": "worldmodel-action/1.0", "control_mode": "cartesian_velocity"},
        "embodiment_schema.json": {"schema": "worldmodel-embodiment/1.0", "required_metadata": ["actuator_gain", "payload_ratio"]},
    }
    for name, payload in schemas.items(): _write_json(output / "contracts" / name, payload)
    _write_json(output / "configuration" / "resolved_training_config.json", config)
    _write_json(output / "configuration" / "runtime_config.json", {"run_id": run_id, "recipe": f"{RECIPE_ID}@{RECIPE_VERSION}", "checkpoint": "model/weights.json", "simulation_eligible": accepted, "hardware_eligible": False})
    _write_json(output / "configuration" / "normalization_statistics.json", {"mean": model.normalizer.mean.tolist(), "scale": model.normalizer.scale.tolist()})
    _write_json(output / "configuration" / "safety_envelope.json", {"workspace_bounds_m": [low, high], "maximum_action_speed_m_s": config["evaluation"]["maximum_action_speed_m_s"], "hardware_safety_review_required": True})
    metrics = {"model": model_metrics, "unconditioned_baseline": baseline_metrics, "conditioned_ratio": ratio, "source_validation_interval_radius_m": radius, "target_interval_coverage": coverage, "maximum_observed_action_speed_m_s": max_speed, "workspace_violations": workspace_violations}
    _write_json(output / "evidence" / "validation_report.json", validation_report)
    _write_json(output / "evidence" / "evaluation_report.json", {"metrics": metrics, "gates": gates, "acceptance_passed": accepted, "selection_trace": selection_trace})
    _write_json(output / "evidence" / "baseline_report.json", {"unconditioned": baseline_metrics, "selection_trace": baseline_trace})
    _write_json(output / "evidence" / "failure_report.json", {"failed_gates": [key for key, passed in gates.items() if not passed], "known_failures": ["uncertainty interval calibrated on source does not meet target-heavy coverage bar" ] if not gates["interval_coverage"] else []})
    _write_text(output / "evidence" / "MODEL_CARD.md", f"# Model Card\n\nRun `{run_id}` uses `{RECIPE_ID}@{RECIPE_VERSION}` and dataset `{replay.manifest.record_sha256}` ({replay.manifest.license}). It predicts structured planar reach/push dynamics for declared actuator gain and payload ratio. Target RMSE: {model_metrics['rmse_m']:.6f} m. Acceptance: {accepted}. Unsupported: pixels, video, 3D scenes, collision safety, real hardware, production deployment, and sim-to-real claims.")
    _write_text(output / "runtime" / "INTEGRATION.md", "# Runtime Integration\n\nLoad `model/weights.json` with the lineage-checked embodiment checkpoint loader and provide canonical structured state, action, goal, and embodiment descriptors. Independent hardware safety controls are mandatory. This package is never automatically hardware-approved.")
    _write_json(output / "artifact_manifest.json", _artifact_manifest(output))
    return TrainingRunResult(run_id, output, True, True, accepted, accepted, False, metrics)


__all__ = ["PLATFORM_VERSION", "RECIPE_ID", "RECIPE_VERSION", "TrainingRunResult", "run_training_project", "validate_training_configuration", "validate_training_dataset"]
