"""Atomic zero-step checkpoint and fail-closed resume contract."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

import torch
from safetensors.torch import load as safe_load

from .body_conditioned_deterministic_sampler import inspect_sampler_plan
from .body_conditioned_execution_bundle import inspect_execution_bundle
from .body_conditioned_optimizer_state import inspect_optimizer_state
from .body_conditioned_train_normalization import inspect_train_normalization
from .body_conditioned_training_recipe import inspect_training_recipe
from .contracts import ContractValidationError


ROOT = Path(__file__).resolve().parents[1]
ZERO_HASH = "0" * 64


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
        raise ContractValidationError("resume checkpoint JSON is unreadable") from exc
    _reject(not isinstance(value, dict), "resume checkpoint JSON root differs")
    return value


def build_initial_resume_checkpoint(bundle_directory: Path, recipe_directory: Path, normalization_directory: Path, sampler_directory: Path, optimizer_state_directory: Path, output_directory: Path) -> dict[str, Any]:
    bundle_directory = bundle_directory.resolve()
    recipe_directory = recipe_directory.resolve()
    normalization_directory = normalization_directory.resolve()
    sampler_directory = sampler_directory.resolve()
    optimizer_state_directory = optimizer_state_directory.resolve()
    bundle = inspect_execution_bundle(bundle_directory)
    recipe = inspect_training_recipe(recipe_directory)
    normalization = inspect_train_normalization(normalization_directory, bundle_directory)
    sampler = inspect_sampler_plan(sampler_directory, bundle_directory, recipe_directory)
    optimizer = inspect_optimizer_state(optimizer_state_directory, bundle_directory, recipe_directory, normalization_directory, sampler_directory)
    model_source = bundle_directory / "binding" / "initialized_model.safetensors"
    state_source = optimizer_state_directory / "optimizer_state.safetensors"
    normalization_source = normalization_directory / "statistics.safetensors"
    sampler_source = sampler_directory / "sampler.json"
    run_id = hashlib.sha256(f"body-conditioned-run-v1:{bundle['bundle_id']}:{recipe['compiled_recipe_id']}".encode()).hexdigest()
    scientific = {"schema": "worldmodel.body-conditioned-resume-checkpoint.v1", "run_id": run_id, "checkpoint_sequence": 0, "parent_checkpoint_id": ZERO_HASH, "bundle_id": bundle["bundle_id"], "compiled_recipe_id": recipe["compiled_recipe_id"], "normalization_id": normalization["normalization_id"], "sampler_id": sampler["sampler_id"], "optimizer_state_id": optimizer["optimizer_state_id"], "state": {"optimizer_step": 0, "scheduler_step": 0, "next_global_microbatch": 0, "gradient_accumulation_position": 0, "selected_checkpoint": False, "calibrated": False, "final_test_opened": False}, "payloads": {"model.safetensors": _sha(model_source), "optimizer_state.safetensors": _sha(state_source), "normalization.safetensors": _sha(normalization_source), "sampler.json": _sha(sampler_source), "metrics.jsonl": hashlib.sha256(b"").hexdigest()}, "authority": {"training_executed": False, "evaluated": False, "simulation_eligible": False, "hardware_approved": False, "execution_authorized": False}}
    checkpoint_id = hashlib.sha256(_bytes(scientific)).hexdigest()
    metadata = {**scientific, "checkpoint_id": checkpoint_id}
    status = {"atomic_commit": True, "resume_exact": True, "initialized_only": True, "training_executed": False, "dataset_rows_consumed_for_training": 0, "backward_calls": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    output = output_directory.resolve()
    _reject(output != ROOT and ROOT not in output.parents, "checkpoint output escapes workspace")
    _reject(output.exists(), "checkpoint output already exists")
    temp = output.with_name(output.name + ".tmp-" + checkpoint_id[:16])
    _reject(temp.exists(), "checkpoint temporary output exists")
    try:
        temp.mkdir(parents=True)
        shutil.copy2(model_source, temp / "model.safetensors")
        shutil.copy2(state_source, temp / "optimizer_state.safetensors")
        shutil.copy2(normalization_source, temp / "normalization.safetensors")
        shutil.copy2(sampler_source, temp / "sampler.json")
        (temp / "metrics.jsonl").write_bytes(b"")
        (temp / "checkpoint.json").write_bytes(_bytes(metadata))
        (temp / "status.json").write_bytes(_bytes(status))
        files = {p.name: _sha(p) for p in temp.iterdir() if p.is_file()}
        (temp / "artifact_manifest.json").write_bytes(_bytes({"schema": "worldmodel.body-conditioned-resume-checkpoint-manifest.v1", "checkpoint_id": checkpoint_id, "files": files}))
        temp.rename(output)
    except Exception:
        if temp.exists():
            shutil.rmtree(temp)
        raise
    return inspect_resume_checkpoint(output, bundle_directory, recipe_directory, normalization_directory, sampler_directory, optimizer_state_directory)


def inspect_resume_checkpoint(directory: Path, bundle_directory: Path, recipe_directory: Path, normalization_directory: Path, sampler_directory: Path, optimizer_state_directory: Path) -> dict[str, Any]:
    directory = directory.resolve()
    bundle_directory = bundle_directory.resolve()
    recipe_directory = recipe_directory.resolve()
    normalization_directory = normalization_directory.resolve()
    sampler_directory = sampler_directory.resolve()
    optimizer_state_directory = optimizer_state_directory.resolve()
    bundle = inspect_execution_bundle(bundle_directory)
    recipe = inspect_training_recipe(recipe_directory)
    normalization = inspect_train_normalization(normalization_directory, bundle_directory)
    sampler = inspect_sampler_plan(sampler_directory, bundle_directory, recipe_directory)
    optimizer = inspect_optimizer_state(optimizer_state_directory, bundle_directory, recipe_directory, normalization_directory, sampler_directory)
    metadata = _json(directory / "checkpoint.json")
    status = _json(directory / "status.json")
    manifest = _json(directory / "artifact_manifest.json")
    files = {p.name: _sha(p) for p in directory.iterdir() if p.is_file() and p.name != "artifact_manifest.json"}
    _reject(manifest != {"schema": "worldmodel.body-conditioned-resume-checkpoint-manifest.v1", "checkpoint_id": metadata.get("checkpoint_id"), "files": files}, "checkpoint manifest differs")
    required = {"model.safetensors", "optimizer_state.safetensors", "normalization.safetensors", "sampler.json", "metrics.jsonl", "checkpoint.json", "status.json"}
    _reject(set(files) != required, "checkpoint file set differs")
    for name in ("model.safetensors", "optimizer_state.safetensors", "normalization.safetensors"):
        try:
            tensors = safe_load((directory / name).read_bytes())
        except Exception as exc:
            raise ContractValidationError("checkpoint SafeTensors payload is unreadable") from exc
        _reject(any(torch.is_floating_point(value) and not bool(torch.isfinite(value).all()) for value in tensors.values()), "checkpoint contains non-finite tensors")
    _reject((directory / "metrics.jsonl").read_bytes() != b"", "initial checkpoint metrics history differs")
    scientific = {k: v for k, v in metadata.items() if k != "checkpoint_id"}
    _reject(metadata.get("checkpoint_id") != hashlib.sha256(_bytes(scientific)).hexdigest(), "checkpoint identity differs")
    expected_run_id = hashlib.sha256(f"body-conditioned-run-v1:{bundle['bundle_id']}:{recipe['compiled_recipe_id']}".encode()).hexdigest()
    expected_payloads = {"model.safetensors": _sha(bundle_directory / "binding" / "initialized_model.safetensors"), "optimizer_state.safetensors": _sha(optimizer_state_directory / "optimizer_state.safetensors"), "normalization.safetensors": _sha(normalization_directory / "statistics.safetensors"), "sampler.json": _sha(sampler_directory / "sampler.json"), "metrics.jsonl": hashlib.sha256(b"").hexdigest()}
    _reject(metadata.get("run_id") != expected_run_id or metadata.get("checkpoint_sequence") != 0 or metadata.get("parent_checkpoint_id") != ZERO_HASH or metadata.get("bundle_id") != bundle["bundle_id"] or metadata.get("compiled_recipe_id") != recipe["compiled_recipe_id"] or metadata.get("normalization_id") != normalization["normalization_id"] or metadata.get("sampler_id") != sampler["sampler_id"] or metadata.get("optimizer_state_id") != optimizer["optimizer_state_id"] or metadata.get("payloads") != expected_payloads, "checkpoint lineage or payload differs")
    expected_state = {"optimizer_step": 0, "scheduler_step": 0, "next_global_microbatch": 0, "gradient_accumulation_position": 0, "selected_checkpoint": False, "calibrated": False, "final_test_opened": False}
    expected_status = {"atomic_commit": True, "resume_exact": True, "initialized_only": True, "training_executed": False, "dataset_rows_consumed_for_training": 0, "backward_calls": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    _reject(metadata.get("state") != expected_state or status != expected_status or any(metadata.get("authority", {}).values()), "checkpoint state or authority differs")
    return {"checkpoint_id": metadata["checkpoint_id"], "run_id": metadata["run_id"], "checkpoint_sequence": metadata["checkpoint_sequence"], "parent_checkpoint_id": metadata["parent_checkpoint_id"], "bundle_id": metadata["bundle_id"], "compiled_recipe_id": metadata["compiled_recipe_id"], "normalization_id": metadata["normalization_id"], "sampler_id": metadata["sampler_id"], "optimizer_state_id": metadata["optimizer_state_id"], "payloads": metadata["payloads"], "state": metadata["state"], "status": status}


def resume_from_checkpoint(directory: Path, bundle_directory: Path, recipe_directory: Path, normalization_directory: Path, sampler_directory: Path, optimizer_state_directory: Path, expected_run_id: str, minimum_checkpoint_sequence: int, expected_parent_checkpoint_id: str) -> dict[str, Any]:
    checkpoint = inspect_resume_checkpoint(directory, bundle_directory, recipe_directory, normalization_directory, sampler_directory, optimizer_state_directory)
    _reject(not isinstance(expected_run_id, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_run_id) or checkpoint["run_id"] != expected_run_id, "resume run identity differs")
    _reject(not isinstance(minimum_checkpoint_sequence, int) or isinstance(minimum_checkpoint_sequence, bool) or minimum_checkpoint_sequence < 0 or checkpoint["checkpoint_sequence"] < minimum_checkpoint_sequence, "resume checkpoint rollback detected")
    _reject(not isinstance(expected_parent_checkpoint_id, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_parent_checkpoint_id) or checkpoint["parent_checkpoint_id"] != expected_parent_checkpoint_id, "resume parent lineage differs")
    return {"checkpoint_id": checkpoint["checkpoint_id"], "run_id": checkpoint["run_id"], "checkpoint_sequence": checkpoint["checkpoint_sequence"], "state": checkpoint["state"], "resume_verified": True, "training_executed": False, "optimizer_steps": 0}


__all__ = ["build_initial_resume_checkpoint", "inspect_resume_checkpoint", "resume_from_checkpoint"]
