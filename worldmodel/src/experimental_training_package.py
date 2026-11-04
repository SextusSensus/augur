"""Immutable, independently authorized experimental training package."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Mapping

from .contracts import ContractValidationError
from .sealed_evaluation import canonical

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ROLES = {
    "known_contexts", "novelty_contexts", "sealed_integration_evaluation",
    "old_retention_evaluation", "interface_probes", "reference_selection",
    "novelty_report", "integration_proposal", "integration_evaluation",
    "interface_audit", "training_entrypoint",
}


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _load(path: Path, label: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError(f"{label} is unreadable JSON") from exc


def _resolve(relative: object) -> Path:
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ContractValidationError("package artifact path must be relative")
    path = (ROOT / relative).resolve()
    root = ROOT.resolve()
    if path == root or root not in path.parents or not path.is_file():
        raise ContractValidationError("package artifact escapes workspace or is missing")
    return path


def _actor(value: object, role: str) -> dict:
    if not isinstance(value, Mapping) or set(value) != {"entity_id", "role"} or value.get("role") != role or not isinstance(value.get("entity_id"), str) or not value["entity_id"]:
        raise ContractValidationError("experimental training authority identity is invalid")
    return dict(value)


def _validate_recipe(recipe: object) -> dict:
    required = {"schema_version", "recipe_id", "recipe_version", "model_entrypoint", "training_method", "optimizer", "epochs", "batch_size", "random_seeds", "deterministic_algorithms", "compute_profile", "sampling", "objectives", "mandatory_post_training_audits", "interface_policy", "checkpoint_format", "network_required", "training_enabled_by_default"}
    if not isinstance(recipe, Mapping) or set(recipe) != required or recipe.get("schema_version") != "worldmodel-novelty-integration-training-recipe/1.0":
        raise ContractValidationError("experimental training recipe fields differ")
    if recipe["model_entrypoint"] != "src.trainable_dynamics_plugin:TrainableStructuredDynamicsPlugin" or recipe["training_enabled_by_default"] is not False or recipe["network_required"] is not False or recipe["deterministic_algorithms"] is not True:
        raise ContractValidationError("training recipe execution boundary differs")
    optimizer = recipe["optimizer"]
    if not isinstance(optimizer, Mapping) or set(optimizer) != {"name", "learning_rate", "weight_decay"} or optimizer["name"] != "adamw" or any(isinstance(optimizer[key], bool) or not isinstance(optimizer[key], (int, float)) or not math.isfinite(optimizer[key]) or optimizer[key] <= 0 for key in ("learning_rate", "weight_decay")):
        raise ContractValidationError("training optimizer is invalid")
    if not isinstance(recipe["epochs"], int) or isinstance(recipe["epochs"], bool) or recipe["epochs"] <= 0 or not isinstance(recipe["batch_size"], int) or isinstance(recipe["batch_size"], bool) or recipe["batch_size"] <= 0:
        raise ContractValidationError("training schedule is invalid")
    seeds = recipe["random_seeds"]
    if not isinstance(seeds, list) or len(seeds) < 3 or len(set(seeds)) != len(seeds) or not all(isinstance(seed, int) and not isinstance(seed, bool) and seed >= 0 for seed in seeds):
        raise ContractValidationError("training seeds are invalid")
    sampling = recipe["sampling"]
    if sampling != {"old_support_fraction": 0.75, "novel_support_fraction": 0.25, "interface_training_fraction": 0.0}:
        raise ContractValidationError("training sampling contract differs")
    if set(recipe["mandatory_post_training_audits"]) != {"sealed_novelty_integration", "interface_catastrophic_forgetting", "rollback_qualification"}:
        raise ContractValidationError("mandatory post-training audits differ")
    profile = recipe["compute_profile"]
    if not isinstance(profile, Mapping) or set(profile) != {"accelerator", "maximum_hours", "maximum_memory_gb"} or profile["accelerator"] != "single-gpu" or any(isinstance(profile[key], bool) or not isinstance(profile[key], (int, float)) or profile[key] <= 0 for key in ("maximum_hours", "maximum_memory_gb")):
        raise ContractValidationError("training compute profile is invalid")
    return json.loads(json.dumps(recipe))


def _validate_package(package: object) -> Mapping:
    if not isinstance(package, Mapping) or package.get("schema_version") != "worldmodel-experimental-training-package/1.0" or package.get("package_id") != _identity(package, "package_id"):
        raise ContractValidationError("experimental training package identity is invalid")
    return package


def _verify_artifacts(package: Mapping) -> bool:
    if set(package["artifacts"]) != ARTIFACT_ROLES:
        raise ContractValidationError("training package artifact roles differ")
    for artifact in package["artifacts"].values():
        if not isinstance(artifact, Mapping) or set(artifact) != {"path", "sha256", "bytes"}:
            raise ContractValidationError("training package artifact descriptor differs")
        path = _resolve(artifact["path"])
        if path.stat().st_size != artifact["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest() != artifact["sha256"]:
            raise ContractValidationError("training package artifact integrity failure")
    recipe_path = _resolve(package["recipe"]["path"])
    if hashlib.sha256(recipe_path.read_bytes()).hexdigest() != package["recipe"]["sha256"]:
        raise ContractValidationError("training package recipe integrity failure")
    return True


def build_package(recipe_path: str, artifact_paths: Mapping[str, str], builder: Mapping) -> dict:
    builder = _actor(builder, "experimental_training_package_builder")
    if not isinstance(artifact_paths, Mapping) or set(artifact_paths) != ARTIFACT_ROLES:
        raise ContractValidationError("experimental training artifact roles differ")
    resolved_recipe = _resolve(recipe_path)
    recipe = _validate_recipe(_load(resolved_recipe, "experimental training recipe"))
    artifacts = {}
    for role, relative in sorted(artifact_paths.items()):
        path = _resolve(relative)
        artifacts[role] = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}
    novelty = _load(_resolve(artifact_paths["novelty_report"]), "novelty report")
    integration = _load(_resolve(artifact_paths["integration_evaluation"]), "integration evaluation")
    interface = _load(_resolve(artifact_paths["interface_audit"]), "interface audit")
    if novelty.get("status") != "novel_regime_candidate" or integration.get("experiment_accepted") is not True or integration.get("integration_applied") is not False or interface.get("audit_accepted") is not True or interface.get("integration_applied") is not False:
        raise ContractValidationError("training package upstream evidence is not accepted and unapplied")
    package = {
        "schema_version": "worldmodel-experimental-training-package/1.0",
        "builder": builder,
        "recipe": {"path": resolved_recipe.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(resolved_recipe.read_bytes()).hexdigest(), "content": recipe},
        "artifacts": artifacts,
        "expected_outputs": ["checkpoint.json", "training_metrics.json", "seed_reproducibility.json", "post_training_audits.json", "artifact_manifest.json"],
        "output_policy": {"relative_directory": "packages/operator-output", "overwrite": False, "must_be_empty": True},
        "status": {"resolved": True, "authorized": False, "training_enabled_by_default": False, "training_started": False, "training_calls": 0, "command_generated": False, "simulation_eligible": False, "hardware_approved": False},
    }
    package["package_id"] = _identity(package, "package_id")
    _verify_artifacts(package)
    return package


def authorize_package(package: Mapping, authorizer: Mapping) -> dict:
    package = _validate_package(package)
    _verify_artifacts(package)
    authorizer = _actor(authorizer, "independent_experimental_training_authorizer")
    if authorizer["entity_id"] == package["builder"]["entity_id"]:
        raise ContractValidationError("training package builder cannot self-authorize")
    authorization = {"schema_version": "worldmodel-experimental-training-authorization/1.0", "package_id": package["package_id"], "authorizer": authorizer, "scope": "operator_initiated_experimental_training_only", "operator_may_initiate_training": True, "training_started": False, "command_generated": False, "runtime_activation_authorized": False, "simulation_eligible": False, "hardware_approved": False}
    authorization["authorization_id"] = _identity(authorization, "authorization_id")
    return authorization


def dry_run(package: Mapping, authorization: Mapping, environment: Mapping, operator: Mapping) -> dict:
    package = _validate_package(package)
    artifacts_verified = _verify_artifacts(package)
    if not isinstance(authorization, Mapping) or authorization.get("schema_version") != "worldmodel-experimental-training-authorization/1.0" or authorization.get("authorization_id") != _identity(authorization, "authorization_id") or authorization.get("package_id") != package["package_id"] or authorization.get("operator_may_initiate_training") is not True:
        raise ContractValidationError("experimental training authorization is invalid")
    operator = _actor(operator, "experimental_training_operator")
    if operator["entity_id"] in {package["builder"]["entity_id"], authorization["authorizer"]["entity_id"]}:
        raise ContractValidationError("training operator authority is not independent")
    expected_environment = {"python_version", "platform", "accelerator", "available_memory_gb", "output_directory_empty", "network_enabled"}
    if not isinstance(environment, Mapping) or set(environment) != expected_environment:
        raise ContractValidationError("training dry-run environment fields differ")
    memory = environment["available_memory_gb"]
    required = package["recipe"]["content"]["compute_profile"]
    compatible = isinstance(environment["python_version"], str) and bool(environment["python_version"]) and isinstance(environment["platform"], str) and bool(environment["platform"]) and environment["accelerator"] == required["accelerator"] and isinstance(memory, (int, float)) and not isinstance(memory, bool) and math.isfinite(memory) and memory >= required["maximum_memory_gb"] and environment["output_directory_empty"] is True and environment["network_enabled"] is False
    report = {"schema_version": "worldmodel-experimental-training-dry-run/1.0", "package_id": package["package_id"], "authorization_id": authorization["authorization_id"], "operator": operator, "environment": dict(environment), "artifacts_verified": artifacts_verified, "environment_compatible": compatible, "ready_for_operator_initiated_training": compatible, "training_started": False, "training_calls": 0, "command_generated": False, "runtime_active": False, "simulation_eligible": False, "hardware_approved": False, "blockers": [] if compatible else ["environment_incompatible"]}
    report["dry_run_id"] = _identity(report, "dry_run_id")
    return report


def execute_training(*_):
    raise ContractValidationError("training execution is intentionally external and operator initiated")


__all__ = ["ARTIFACT_ROLES", "authorize_package", "build_package", "dry_run", "execute_training"]
