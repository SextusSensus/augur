"""Immutable, self-contained future-training bundle; executes no training."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import torch
from safetensors.torch import load as safe_load, save as safe_save

from .body_conditioned_batch_collation import inspect_batch_package, load_role_batch
from .body_conditioned_company_mapping import inspect_company_mapping
from .body_conditioned_heldout_evaluation import HELD_OUT_ROLES, inspect_prediction_request
from .body_conditioned_onboarding import inspect_onboarding_package
from .body_conditioned_training_binding import inspect_body_conditioned_training_binding
from .body_conditioned_training_recipe import inspect_training_recipe
from .contracts import ContractValidationError


ROOT = Path(__file__).resolve().parents[1]
CONFIRMATION = "I_AUTHORIZE_BODY_CONDITIONED_TRAINING"
AUTHORITY = {"training_executed": False, "evaluated": False, "simulation_eligible": False, "hardware_approved": False, "execution_authorized": False}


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
        raise ContractValidationError("execution bundle JSON is unreadable") from exc
    _reject(not isinstance(value, dict), "execution bundle JSON root differs")
    return value


def build_execution_bundle(onboarding_package: Path, recipe_package: Path, binding_package: Path, output_directory: Path) -> dict[str, Any]:
    onboarding_package = onboarding_package.resolve()
    recipe_package = recipe_package.resolve()
    binding_package = binding_package.resolve()
    onboarding = inspect_onboarding_package(onboarding_package)
    recipe = inspect_training_recipe(recipe_package)
    binding = inspect_body_conditioned_training_binding(binding_package)
    batches = inspect_batch_package(onboarding_package / "batches")
    train_inputs, train_targets = load_role_batch(onboarding_package / "batches", "train")
    loss_path = onboarding_package / "inputs" / "loss.json"
    _reject(recipe["model"]["binding_id"] != binding["binding_id"] or recipe["model"]["initialized_checkpoint_sha256"] != binding["checkpoint_sha256"], "recipe and initialized model differ")
    _reject(recipe["loss"]["config_sha256"] != _sha(loss_path), "recipe and loss configuration differ")
    _reject(onboarding["batch_id"] != batches["batch_id"], "onboarding and batch identity differ")
    scientific = {
        "schema": "worldmodel.body-conditioned-execution-bundle.v1",
        "bundle_layout": "train-only-worker-v1",
        "onboarding_id": onboarding["onboarding_id"],
        "compiled_recipe_id": recipe["compiled_recipe_id"],
        "binding_id": binding["binding_id"],
        "initialized_checkpoint_sha256": binding["checkpoint_sha256"],
        "mapping_id": onboarding["mapping_id"],
        "dataset_id": onboarding["dataset_id"],
        "target_id": onboarding["target_id"],
        "batch_id": onboarding["batch_id"],
        "heldout_request_ids": onboarding["request_ids"],
        "train_record_receipts": batches["roles"]["train"]["record_receipts"],
        "train_rows": batches["roles"]["train"]["rows"],
        "loss_config_sha256": _sha(loss_path),
        "confirmation": {"required": True, "phrase_sha256": hashlib.sha256(CONFIRMATION.encode()).hexdigest(), "received": False},
        "lifecycle": {"state": "prepared-not-authorized", "launchable": False, "next_gate": "train-only-normalization"},
        "authority": AUTHORITY,
    }
    bundle_id = hashlib.sha256(_bytes(scientific)).hexdigest()
    metadata = {**scientific, "bundle_id": bundle_id}
    status = {"self_contained": True, "relocatable": True, "lineage_verified": True, "explicit_confirmation_required": True, "confirmation_received": False, "launchable": False, "training_executed": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    output = output_directory.resolve()
    _reject(output != ROOT and ROOT not in output.parents, "execution bundle output escapes workspace")
    _reject(output.exists(), "execution bundle output already exists")
    temp = output.with_name(output.name + ".tmp-" + bundle_id[:16])
    _reject(temp.exists(), "execution bundle temporary output exists")
    try:
        temp.mkdir(parents=True)
        shutil.copytree(recipe_package, temp / "recipe")
        shutil.copytree(binding_package, temp / "binding")
        shutil.copytree(onboarding_package / "mapping", temp / "mapping")
        for role in HELD_OUT_ROLES:
            shutil.copytree(onboarding_package / "heldout" / role / "request", temp / "heldout" / role / "request")
        (temp / "provenance").mkdir()
        shutil.copy2(onboarding_package / "onboarding.json", temp / "provenance" / "onboarding.json")
        (temp / "inputs").mkdir()
        shutil.copy2(loss_path, temp / "inputs" / "loss.json")
        train_tensors = {**{"input__" + k: v.contiguous() for k, v in train_inputs.items()}, **{"target__" + k: v.contiguous() for k, v in train_targets.items()}}
        train_payload = safe_save(dict(sorted(train_tensors.items())))
        (temp / "train.safetensors").write_bytes(train_payload)
        train_metadata = {"schema": "worldmodel.body-conditioned-train-tensors.v1", "batch_id": batches["batch_id"], "record_receipts": batches["roles"]["train"]["record_receipts"], "rows": batches["roles"]["train"]["rows"], "fields": sorted(train_tensors), "tensor_shapes": {k: list(v.shape) for k, v in train_tensors.items()}, "tensor_dtypes": {k: str(v.dtype) for k, v in train_tensors.items()}, "train_tensors_sha256": hashlib.sha256(train_payload).hexdigest()}
        (temp / "train.json").write_bytes(_bytes(train_metadata))
        (temp / "bundle.json").write_bytes(_bytes(metadata))
        (temp / "status.json").write_bytes(_bytes(status))
        files = {p.relative_to(temp).as_posix(): _sha(p) for p in temp.rglob("*") if p.is_file()}
        manifest = {"schema": "worldmodel.body-conditioned-execution-bundle-manifest.v1", "bundle_id": bundle_id, "files": dict(sorted(files.items()))}
        (temp / "artifact_manifest.json").write_bytes(_bytes(manifest))
        temp.rename(output)
    except Exception:
        if temp.exists():
            shutil.rmtree(temp)
        raise
    return inspect_execution_bundle(output)


def inspect_execution_bundle(directory: Path) -> dict[str, Any]:
    directory = directory.resolve()
    metadata = _json(directory / "bundle.json")
    status = _json(directory / "status.json")
    manifest = _json(directory / "artifact_manifest.json")
    provenance = _json(directory / "provenance" / "onboarding.json")
    recipe = inspect_training_recipe(directory / "recipe")
    binding = inspect_body_conditioned_training_binding(directory / "binding")
    mapping = inspect_company_mapping(directory / "mapping")
    requests = {role: inspect_prediction_request(directory / "heldout" / role / "request") for role in HELD_OUT_ROLES}
    train_metadata = _json(directory / "train.json")
    try:
        train_tensors = safe_load((directory / "train.safetensors").read_bytes())
    except Exception as exc:
        raise ContractValidationError("execution bundle train tensors are unreadable") from exc
    files = {p.relative_to(directory).as_posix(): _sha(p) for p in directory.rglob("*") if p.is_file() and p.relative_to(directory).as_posix() != "artifact_manifest.json"}
    _reject(manifest != {"schema": "worldmodel.body-conditioned-execution-bundle-manifest.v1", "bundle_id": metadata.get("bundle_id"), "files": dict(sorted(files.items()))}, "execution bundle manifest differs")
    scientific = {k: v for k, v in metadata.items() if k != "bundle_id"}
    _reject(metadata.get("bundle_id") != hashlib.sha256(_bytes(scientific)).hexdigest(), "execution bundle identity differs")
    provenance_scientific = {k: v for k, v in provenance.items() if k != "onboarding_id"}
    _reject(provenance.get("onboarding_id") != hashlib.sha256(_bytes(provenance_scientific)).hexdigest(), "execution bundle onboarding provenance differs")
    _reject(train_metadata.get("schema") != "worldmodel.body-conditioned-train-tensors.v1" or train_metadata.get("train_tensors_sha256") != _sha(directory / "train.safetensors") or set(train_tensors) != set(train_metadata.get("fields", [])), "execution bundle train tensor identity differs")
    _reject(any(list(v.shape) != train_metadata["tensor_shapes"].get(k) or str(v.dtype) != train_metadata["tensor_dtypes"].get(k) or (torch.is_floating_point(v) and not bool(torch.isfinite(v).all())) for k, v in train_tensors.items()), "execution bundle train tensors differ")
    _reject(any(not (k.startswith("input__") or k.startswith("target__")) for k in train_tensors) or any(role + "__" in k for role in HELD_OUT_ROLES for k in train_tensors), "execution bundle train role isolation differs")
    expected = {
        "onboarding_id": provenance["onboarding_id"],
        "compiled_recipe_id": recipe["compiled_recipe_id"],
        "binding_id": binding["binding_id"],
        "initialized_checkpoint_sha256": binding["checkpoint_sha256"],
        "mapping_id": mapping["mapping_id"],
        "dataset_id": provenance["dataset_id"],
        "target_id": provenance["target_id"],
        "batch_id": train_metadata["batch_id"],
        "heldout_request_ids": {role: requests[role]["request_id"] for role in HELD_OUT_ROLES},
        "train_record_receipts": train_metadata["record_receipts"],
        "train_rows": train_metadata["rows"],
        "loss_config_sha256": _sha(directory / "inputs" / "loss.json"),
    }
    _reject(any(metadata.get(k) != v for k, v in expected.items()), "execution bundle lineage differs")
    _reject(recipe["model"]["binding_id"] != binding["binding_id"] or recipe["model"]["initialized_checkpoint_sha256"] != binding["checkpoint_sha256"] or recipe["loss"]["config_sha256"] != expected["loss_config_sha256"], "execution bundle scientific binding differs")
    _reject(metadata.get("confirmation") != {"required": True, "phrase_sha256": hashlib.sha256(CONFIRMATION.encode()).hexdigest(), "received": False} or metadata.get("lifecycle") != {"state": "prepared-not-authorized", "launchable": False, "next_gate": "train-only-normalization"} or metadata.get("authority") != AUTHORITY, "execution bundle lifecycle differs")
    expected_status = {"self_contained": True, "relocatable": True, "lineage_verified": True, "explicit_confirmation_required": True, "confirmation_received": False, "launchable": False, "training_executed": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    _reject(status != expected_status, "execution bundle status differs")
    return {"bundle_id": metadata["bundle_id"], **expected, "confirmation": metadata["confirmation"], "lifecycle": metadata["lifecycle"], "status": status}


__all__ = ["CONFIRMATION", "build_execution_bundle", "inspect_execution_bundle"]
