"""Strict versioned recipe for future body-conditioned graph training."""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
from pathlib import Path
from typing import Any

from .contracts import ContractValidationError


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "worldmodel.body-conditioned-training-recipe.v1"
AUTHORITY = {
    "training_executed": False,
    "evaluated": False,
    "simulation_eligible": False,
    "hardware_approved": False,
    "execution_authorized": False,
}
LOSS_TERMS = {
    "position_mse",
    "orientation_sign_invariant",
    "linear_velocity_mse",
    "angular_velocity_mse",
    "heteroscedastic_residual_nll",
    "body_contact_cross_entropy",
    "contact_mode_cross_entropy",
    "constraint_binary_cross_entropy",
    "feasibility_binary_cross_entropy",
}
HEX64 = re.compile(r"[0-9a-f]{64}")
EXPECTED_BINDING_ID = "a42f46de803424bc537cc327d30d28b9ba7e2a41b52aa43b8ea5e361ac4cfcbc"
EXPECTED_CHECKPOINT_SHA256 = "79a80413135406f58de2572e19300024e58bcfb80565a143d3c6504106871b03"
EXPECTED_LOSS_SHA256 = "12762d9746da365d6ddc4e06c033b1cc6796d0176287a3dcdf68912d4a04147b"


def _bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def _json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("training recipe JSON is unreadable") from exc
    _reject(not isinstance(value, dict), "training recipe root differs")
    return value


def validate_training_recipe(recipe: dict[str, Any]) -> None:
    expected = {"schema", "recipe_id", "model", "loss", "optimizer", "schedule", "batching", "determinism", "checkpoint", "selection", "calibration", "final_test", "export", "authority"}
    _reject(set(recipe) != expected or recipe.get("schema") != SCHEMA, "training recipe fields or schema differ")
    _reject(not isinstance(recipe["recipe_id"], str) or not recipe["recipe_id"], "training recipe identity differs")
    model = recipe["model"]
    _reject(
        not isinstance(model, dict)
        or set(model) != {"family", "binding_id", "initialized_checkpoint_sha256", "parameter_count", "trainable_scope", "analytic_proposal_required"}
        or model["family"] != "body-conditioned-physics-graph-core"
        or model["binding_id"] != EXPECTED_BINDING_ID
        or model["initialized_checkpoint_sha256"] != EXPECTED_CHECKPOINT_SHA256
        or model["parameter_count"] != 893476
        or model["trainable_scope"] != "all-model-parameters"
        or model["analytic_proposal_required"] is not True,
        "training recipe model differs",
    )
    loss = recipe["loss"]
    _reject(
        not isinstance(loss, dict)
        or set(loss) != {"schema", "config_sha256", "terms", "quaternion_sign_invariant", "mask_reduction"}
        or loss["schema"] != "worldmodel.body-conditioned-supervised-loss.v1"
        or loss["config_sha256"] != EXPECTED_LOSS_SHA256
        or not isinstance(loss["terms"], dict)
        or set(loss["terms"]) != LOSS_TERMS
        or any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or v < 0 for v in loss["terms"].values())
        or not any(loss["terms"].values())
        or loss["quaternion_sign_invariant"] is not True
        or loss["mask_reduction"] != "mean_over_valid_elements",
        "training recipe loss differs",
    )
    optimizer = recipe["optimizer"]
    _reject(
        not isinstance(optimizer, dict)
        or set(optimizer) != {"id", "learning_rate", "betas", "epsilon", "weight_decay", "gradient_norm_clip"}
        or optimizer["id"] != "adamw"
        or optimizer["betas"] != [0.9, 0.999]
        or any(not isinstance(optimizer[k], (int, float)) or isinstance(optimizer[k], bool) or not math.isfinite(optimizer[k]) or optimizer[k] <= 0 for k in ("learning_rate", "epsilon", "weight_decay", "gradient_norm_clip")),
        "training recipe optimizer differs",
    )
    schedule = recipe["schedule"]
    _reject(not isinstance(schedule, dict) or set(schedule) != {"id", "warmup_steps", "total_optimizer_steps", "minimum_learning_rate_ratio"} or schedule["id"] != "linear-warmup-cosine" or not isinstance(schedule["warmup_steps"], int) or not isinstance(schedule["total_optimizer_steps"], int) or not 0 < schedule["warmup_steps"] < schedule["total_optimizer_steps"] or not isinstance(schedule["minimum_learning_rate_ratio"], (int, float)) or isinstance(schedule["minimum_learning_rate_ratio"], bool) or not 0 <= schedule["minimum_learning_rate_ratio"] < 1, "training recipe schedule differs")
    batching = recipe["batching"]
    _reject(not isinstance(batching, dict) or set(batching) != {"microbatch_rows", "gradient_accumulation_steps", "shuffle", "drop_last"} or not isinstance(batching["microbatch_rows"], int) or batching["microbatch_rows"] <= 0 or not isinstance(batching["gradient_accumulation_steps"], int) or batching["gradient_accumulation_steps"] <= 0 or batching["shuffle"] is not True or batching["drop_last"] is not False, "training recipe batching differs")
    determinism = recipe["determinism"]
    _reject(not isinstance(determinism, dict) or set(determinism) != {"initialization_seed", "sampler_seed", "torch_deterministic_algorithms"} or any(not isinstance(determinism[k], int) or isinstance(determinism[k], bool) or determinism[k] < 0 for k in ("initialization_seed", "sampler_seed")) or determinism["torch_deterministic_algorithms"] is not True, "training recipe determinism differs")
    checkpoint = recipe["checkpoint"]
    _reject(not isinstance(checkpoint, dict) or set(checkpoint) != {"every_optimizer_steps", "keep_last", "atomic", "resume_exact"} or not isinstance(checkpoint["every_optimizer_steps"], int) or checkpoint["every_optimizer_steps"] <= 0 or not isinstance(checkpoint["keep_last"], int) or checkpoint["keep_last"] <= 0 or checkpoint["atomic"] is not True or checkpoint["resume_exact"] is not True, "training recipe checkpoint differs")
    _reject(recipe["selection"] != {"role": "validation", "metric": "position_rmse_m", "direction": "minimize", "tie_break": "lowest-step-then-checkpoint-sha256", "targets_exposed": False}, "training recipe selection differs")
    _reject(recipe["calibration"] != {"role": "calibration", "method": "temperature-and-aleatoric-scale", "after_selection_only": True, "may_change_model_weights": False, "targets_exposed": False}, "training recipe calibration differs")
    _reject(recipe["final_test"] != {"role": "test", "single_use": True, "after_calibration_only": True, "may_change_selection": False, "may_change_hyperparameters": False, "targets_exposed": False}, "training recipe final-test policy differs")
    _reject(recipe["export"] != {"weights": "safetensors", "optimizer_state_included": False, "model_card_required": True, "runtime_manifest_required": True, "hardware_authority_granted": False}, "training recipe export differs")
    _reject(recipe["authority"] != AUTHORITY, "training recipe authority differs")


def compile_training_recipe(config_path: Path, output_directory: Path) -> dict[str, Any]:
    config_path = config_path.resolve()
    recipe = _json(config_path)
    validate_training_recipe(recipe)
    scientific = {"schema": "worldmodel.compiled-body-conditioned-training-recipe.v1", "source_sha256": _sha(config_path), "recipe": recipe, "authority": AUTHORITY}
    compiled_id = hashlib.sha256(_bytes(scientific)).hexdigest()
    metadata = {**scientific, "compiled_recipe_id": compiled_id}
    status = {"compiled": True, "configuration_only": True, "training_executed": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    output = output_directory.resolve()
    _reject(output != ROOT and ROOT not in output.parents, "recipe output escapes workspace")
    _reject(output.exists(), "recipe output already exists")
    temp = output.with_name(output.name + ".tmp-" + compiled_id[:16])
    _reject(temp.exists(), "recipe temporary output exists")
    try:
        temp.mkdir(parents=True)
        (temp / "source_recipe.json").write_bytes(config_path.read_bytes())
        (temp / "compiled_recipe.json").write_bytes(_bytes(metadata))
        (temp / "status.json").write_bytes(_bytes(status))
        files = {p.name: _sha(p) for p in temp.iterdir() if p.is_file()}
        manifest = {"schema": "worldmodel.compiled-body-conditioned-training-recipe-manifest.v1", "compiled_recipe_id": compiled_id, "files": files}
        (temp / "artifact_manifest.json").write_bytes(_bytes(manifest))
        temp.rename(output)
    except Exception:
        if temp.exists():
            shutil.rmtree(temp)
        raise
    return inspect_training_recipe(output)


def inspect_training_recipe(directory: Path) -> dict[str, Any]:
    directory = directory.resolve()
    manifest = _json(directory / "artifact_manifest.json")
    metadata = _json(directory / "compiled_recipe.json")
    source = _json(directory / "source_recipe.json")
    status = _json(directory / "status.json")
    files = {p.name: _sha(p) for p in directory.iterdir() if p.is_file() and p.name != "artifact_manifest.json"}
    _reject(manifest != {"schema": "worldmodel.compiled-body-conditioned-training-recipe-manifest.v1", "compiled_recipe_id": metadata.get("compiled_recipe_id"), "files": files}, "recipe manifest differs")
    validate_training_recipe(source)
    scientific = {k: v for k, v in metadata.items() if k != "compiled_recipe_id"}
    _reject(metadata.get("compiled_recipe_id") != hashlib.sha256(_bytes(scientific)).hexdigest() or metadata.get("source_sha256") != _sha(directory / "source_recipe.json") or metadata.get("recipe") != source, "compiled recipe identity differs")
    expected_status = {"compiled": True, "configuration_only": True, "training_executed": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    _reject(status != expected_status, "compiled recipe status differs")
    return {"compiled_recipe_id": metadata["compiled_recipe_id"], "recipe_id": source["recipe_id"], "model": source["model"], "loss": source["loss"], "optimizer": source["optimizer"], "schedule": source["schedule"], "batching": source["batching"], "selection": source["selection"], "calibration": source["calibration"], "final_test": source["final_test"], "export": source["export"], "status": status}


__all__ = ["compile_training_recipe", "inspect_training_recipe", "validate_training_recipe"]
