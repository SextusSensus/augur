"""Typed zero-step optimizer, scheduler, sampler, and RNG state contract."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import torch
from safetensors.torch import load as safe_load, save as safe_save

from .body_conditioned_deterministic_sampler import inspect_sampler_plan
from .body_conditioned_execution_bundle import inspect_execution_bundle
from .body_conditioned_physics_graph import BodyConditionedPhysicsGraphCore, PhysicsGraphConfig
from .body_conditioned_train_normalization import inspect_train_normalization
from .body_conditioned_training_recipe import inspect_training_recipe
from .contracts import ContractValidationError


ROOT = Path(__file__).resolve().parents[1]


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
        raise ContractValidationError("optimizer-state JSON is unreadable") from exc
    _reject(not isinstance(value, dict), "optimizer-state JSON root differs")
    return value


def _model(bundle_directory: Path) -> tuple[BodyConditionedPhysicsGraphCore, dict[str, torch.Tensor]]:
    job = _json(bundle_directory / "binding" / "job.json")
    config = PhysicsGraphConfig(
        hidden_dimension=job["model"]["hidden_dimension"],
        message_layers=job["model"]["message_layers"],
        type_count=job["model"]["type_count"],
        epistemic_member_id=job["model"]["epistemic_member_id"],
    )
    model = BodyConditionedPhysicsGraphCore(config)
    initialized = safe_load((bundle_directory / "binding" / "initialized_model.safetensors").read_bytes())
    try:
        model.load_state_dict(initialized, strict=True)
    except Exception as exc:
        raise ContractValidationError("initialized model state differs") from exc
    return model, initialized


def _state(bundle_directory: Path, recipe_directory: Path) -> tuple[dict[str, torch.Tensor], list[dict[str, Any]], dict[str, Any]]:
    recipe_raw = _json(recipe_directory / "source_recipe.json")
    model, initialized = _model(bundle_directory)
    tensors: dict[str, torch.Tensor] = {}
    manifest = []
    for name, parameter in model.named_parameters():
        source = initialized[name].detach().cpu().contiguous()
        _reject(tuple(source.shape) != tuple(parameter.shape) or source.dtype != parameter.dtype, "trainable parameter and initialized tensor differ")
        tensors["exp_avg__" + name] = torch.zeros_like(source)
        tensors["exp_avg_sq__" + name] = torch.zeros_like(source)
        manifest.append({"name": name, "shape": list(source.shape), "dtype": str(source.dtype), "numel": source.numel(), "initialized_tensor_sha256": hashlib.sha256(bytes(source.numpy())).hexdigest()})
    seed = recipe_raw["determinism"]["sampler_seed"]
    generator = torch.Generator(device="cpu")
    generator.manual_seed(seed)
    tensors["torch_cpu_rng_state"] = generator.get_state().contiguous()
    tensors["optimizer_step"] = torch.tensor(0, dtype=torch.int64)
    tensors["scheduler_step"] = torch.tensor(0, dtype=torch.int64)
    tensors["sampler_next_global_microbatch"] = torch.tensor(0, dtype=torch.int64)
    tensors["gradient_accumulation_position"] = torch.tensor(0, dtype=torch.int64)
    tensors["gradient_scale"] = torch.tensor(1.0, dtype=torch.float64)
    tensors["current_learning_rate"] = torch.tensor(0.0, dtype=torch.float64)
    runtime = {
        "optimizer": {**recipe_raw["optimizer"], "step": 0, "state_allocation": "explicit-zero-moments"},
        "scheduler": {**recipe_raw["schedule"], "step": 0, "current_learning_rate": 0.0},
        "sampler": {"next_global_microbatch": 0, "gradient_accumulation_position": 0},
        "rng": {"python_seed": seed, "numpy_seed": seed, "torch_cpu_seed": seed, "torch_cpu_state_sha256": hashlib.sha256(bytes(tensors["torch_cpu_rng_state"].numpy())).hexdigest(), "cuda_state": "not-initialized"},
        "gradient_scaler": {"enabled": False, "scale": 1.0, "growth_tracker": 0, "reason": "mixed-precision-not-enabled-by-recipe"},
    }
    return tensors, manifest, runtime


def build_optimizer_state(bundle_directory: Path, recipe_directory: Path, normalization_directory: Path, sampler_directory: Path, output_directory: Path) -> dict[str, Any]:
    bundle_directory = bundle_directory.resolve()
    recipe_directory = recipe_directory.resolve()
    normalization_directory = normalization_directory.resolve()
    sampler_directory = sampler_directory.resolve()
    bundle = inspect_execution_bundle(bundle_directory)
    recipe = inspect_training_recipe(recipe_directory)
    normalization = inspect_train_normalization(normalization_directory, bundle_directory)
    sampler = inspect_sampler_plan(sampler_directory, bundle_directory, recipe_directory)
    tensors, parameters, runtime = _state(bundle_directory, recipe_directory)
    payload = safe_save(dict(sorted(tensors.items())))
    scientific = {"schema": "worldmodel.body-conditioned-optimizer-state.v1", "bundle_id": bundle["bundle_id"], "compiled_recipe_id": recipe["compiled_recipe_id"], "normalization_id": normalization["normalization_id"], "sampler_id": sampler["sampler_id"], "initialized_checkpoint_sha256": bundle["initialized_checkpoint_sha256"], "trainable_parameters": parameters, "trainable_parameter_count": sum(item["numel"] for item in parameters), "trainable_parameter_tensors": len(parameters), "runtime": runtime, "state_tensor_shapes": {k: list(v.shape) for k, v in tensors.items()}, "state_tensor_dtypes": {k: str(v.dtype) for k, v in tensors.items()}, "state_tensors_sha256": hashlib.sha256(payload).hexdigest(), "authority": {"training_executed": False, "evaluated": False, "simulation_eligible": False, "hardware_approved": False, "execution_authorized": False}}
    state_id = hashlib.sha256(_bytes(scientific)).hexdigest()
    metadata = {**scientific, "optimizer_state_id": state_id}
    status = {"initialized_only": True, "all_trainable_parameters_bound": True, "optimizer_step": 0, "scheduler_step": 0, "sampler_cursor": 0, "training_executed": False, "dataset_rows_consumed_for_training": 0, "backward_calls": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    output = output_directory.resolve()
    _reject(output != ROOT and ROOT not in output.parents, "optimizer-state output escapes workspace")
    _reject(output.exists(), "optimizer-state output already exists")
    temp = output.with_name(output.name + ".tmp-" + state_id[:16])
    _reject(temp.exists(), "optimizer-state temporary output exists")
    try:
        temp.mkdir(parents=True)
        (temp / "optimizer_state.safetensors").write_bytes(payload)
        (temp / "optimizer_state.json").write_bytes(_bytes(metadata))
        (temp / "status.json").write_bytes(_bytes(status))
        files = {p.name: _sha(p) for p in temp.iterdir() if p.is_file()}
        (temp / "artifact_manifest.json").write_bytes(_bytes({"schema": "worldmodel.body-conditioned-optimizer-state-manifest.v1", "optimizer_state_id": state_id, "files": files}))
        temp.rename(output)
    except Exception:
        if temp.exists():
            shutil.rmtree(temp)
        raise
    return inspect_optimizer_state(output, bundle_directory, recipe_directory, normalization_directory, sampler_directory)


def inspect_optimizer_state(directory: Path, bundle_directory: Path, recipe_directory: Path, normalization_directory: Path, sampler_directory: Path) -> dict[str, Any]:
    directory = directory.resolve()
    bundle_directory = bundle_directory.resolve()
    recipe_directory = recipe_directory.resolve()
    bundle = inspect_execution_bundle(bundle_directory)
    recipe = inspect_training_recipe(recipe_directory)
    normalization = inspect_train_normalization(normalization_directory.resolve(), bundle_directory)
    sampler = inspect_sampler_plan(sampler_directory.resolve(), bundle_directory, recipe_directory)
    metadata = _json(directory / "optimizer_state.json")
    status = _json(directory / "status.json")
    manifest = _json(directory / "artifact_manifest.json")
    files = {p.name: _sha(p) for p in directory.iterdir() if p.is_file() and p.name != "artifact_manifest.json"}
    _reject(manifest != {"schema": "worldmodel.body-conditioned-optimizer-state-manifest.v1", "optimizer_state_id": metadata.get("optimizer_state_id"), "files": files}, "optimizer-state manifest differs")
    try:
        tensors = safe_load((directory / "optimizer_state.safetensors").read_bytes())
    except Exception as exc:
        raise ContractValidationError("optimizer-state SafeTensors is unreadable") from exc
    expected_tensors, expected_parameters, expected_runtime = _state(bundle_directory, recipe_directory)
    _reject(set(tensors) != set(expected_tensors) or any(not torch.equal(tensors[k], expected_tensors[k]) for k in tensors), "optimizer state differs from zero-step contract")
    scientific = {k: v for k, v in metadata.items() if k != "optimizer_state_id"}
    _reject(metadata.get("optimizer_state_id") != hashlib.sha256(_bytes(scientific)).hexdigest() or metadata.get("state_tensors_sha256") != _sha(directory / "optimizer_state.safetensors"), "optimizer-state identity differs")
    _reject(metadata.get("bundle_id") != bundle["bundle_id"] or metadata.get("compiled_recipe_id") != recipe["compiled_recipe_id"] or metadata.get("normalization_id") != normalization["normalization_id"] or metadata.get("sampler_id") != sampler["sampler_id"] or metadata.get("initialized_checkpoint_sha256") != bundle["initialized_checkpoint_sha256"] or metadata.get("trainable_parameters") != expected_parameters or metadata.get("runtime") != expected_runtime, "optimizer-state lineage differs")
    _reject(metadata.get("trainable_parameter_count") != 893476 or metadata.get("trainable_parameter_tensors") != len(expected_parameters), "optimizer-state parameter coverage differs")
    expected_status = {"initialized_only": True, "all_trainable_parameters_bound": True, "optimizer_step": 0, "scheduler_step": 0, "sampler_cursor": 0, "training_executed": False, "dataset_rows_consumed_for_training": 0, "backward_calls": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    _reject(status != expected_status or metadata.get("authority") != {"training_executed": False, "evaluated": False, "simulation_eligible": False, "hardware_approved": False, "execution_authorized": False}, "optimizer-state authority differs")
    return {"optimizer_state_id": metadata["optimizer_state_id"], "bundle_id": metadata["bundle_id"], "compiled_recipe_id": metadata["compiled_recipe_id"], "normalization_id": metadata["normalization_id"], "sampler_id": metadata["sampler_id"], "trainable_parameter_count": metadata["trainable_parameter_count"], "trainable_parameter_tensors": metadata["trainable_parameter_tensors"], "state_tensor_count": len(tensors), "runtime": metadata["runtime"], "status": status}


__all__ = ["build_optimizer_state", "inspect_optimizer_state"]
