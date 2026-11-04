"""Single-config, no-code preparation of a body-conditioned training package."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from .body_conditioned_batch_collation import build_batch_package, inspect_batch_package
from .body_conditioned_company_mapping import compile_company_mapping, inspect_company_mapping
from .body_conditioned_dataset import validate_transition_record
from .body_conditioned_dataset_package import build_graph_dataset_package, inspect_graph_dataset_package
from .body_conditioned_heldout_evaluation import HELD_OUT_ROLES, inspect_prediction_request, prepare_prediction_request
from .body_conditioned_split_audit import audit_graph_dataset_splits
from .body_conditioned_supervised_loss import load_loss_config
from .body_conditioned_target_materialization import build_target_package, inspect_target_package
from .contracts import ContractValidationError


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "worldmodel.body-conditioned-onboarding.v1"
AUTHORITY = {
    "training_executed": False,
    "evaluated": False,
    "simulation_eligible": False,
    "hardware_approved": False,
    "execution_authorized": False,
}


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
        raise ContractValidationError("onboarding JSON is unreadable") from exc
    _reject(not isinstance(value, dict), "onboarding JSON root differs")
    return value


def _resolve_input(config_path: Path, value: Any, suffix: str) -> Path:
    _reject(not isinstance(value, str) or not value, "onboarding input path differs")
    path = (config_path.parent / value).resolve()
    _reject(not path.is_file() or path.suffix.lower() != suffix, "onboarding input file differs")
    return path


def _validate_config(config_path: Path) -> tuple[dict[str, Any], dict[str, Path]]:
    config = _json(config_path)
    _reject(set(config) != {"schema", "mapping_json", "transitions_jsonl", "loss_json", "launch", "authority"}, "onboarding fields differ")
    _reject(config["schema"] != SCHEMA or config["authority"] != AUTHORITY, "onboarding schema or authority differs")
    launch = config["launch"]
    _reject(
        not isinstance(launch, dict)
        or set(launch) != {"mode", "requested_device", "seed", "user_confirmation_required"}
        or launch["mode"] != "dry_run"
        or launch["requested_device"] not in {"cpu", "cuda", "mps"}
        or not isinstance(launch["seed"], int)
        or isinstance(launch["seed"], bool)
        or not 0 <= launch["seed"] <= 2**31 - 1
        or launch["user_confirmation_required"] is not True,
        "onboarding launch declaration differs",
    )
    paths = {
        "mapping": _resolve_input(config_path, config["mapping_json"], ".json"),
        "records": _resolve_input(config_path, config["transitions_jsonl"], ".jsonl"),
        "loss": _resolve_input(config_path, config["loss_json"], ".json"),
    }
    load_loss_config(paths["loss"])
    return config, paths


def prepare_onboarding_package(config_path: Path, output_directory: Path) -> dict[str, Any]:
    config_path = config_path.resolve()
    config, paths = _validate_config(config_path)
    output = output_directory.resolve()
    _reject(output != ROOT and ROOT not in output.parents, "onboarding output escapes workspace")
    _reject(output.exists(), "onboarding output already exists")
    temp = output.with_name(output.name + ".tmp-onboarding")
    _reject(temp.exists(), "onboarding temporary output exists")
    try:
        temp.mkdir(parents=True)
        mapping = compile_company_mapping(paths["mapping"], temp / "mapping")
        dataset = build_graph_dataset_package(paths["records"], temp / "mapping", temp / "dataset")
        audit = audit_graph_dataset_splits(temp / "dataset")
        targets = build_target_package(temp / "dataset", temp / "targets")
        batches = build_batch_package(temp / "dataset", temp / "targets", temp / "batches")
        requests = {}
        for role in HELD_OUT_ROLES:
            requests[role] = prepare_prediction_request(temp / "batches", role, temp / "heldout" / role / "request")
        (temp / "inputs").mkdir()
        shutil.copy2(config_path, temp / "inputs" / "onboarding.json")
        shutil.copy2(paths["mapping"], temp / "inputs" / "mapping.json")
        shutil.copy2(paths["records"], temp / "inputs" / "transitions.jsonl")
        shutil.copy2(paths["loss"], temp / "inputs" / "loss.json")
        scientific = {
            "schema": "worldmodel.prepared-body-conditioned-onboarding.v1",
            "source_digests": {
                "onboarding_json": _sha(config_path),
                "mapping_json": _sha(paths["mapping"]),
                "transitions_jsonl": _sha(paths["records"]),
                "loss_json": _sha(paths["loss"]),
            },
            "mapping_id": mapping["mapping_id"],
            "dataset_id": dataset["dataset_id"],
            "split_audit_id": audit["audit_id"],
            "target_id": targets["target_id"],
            "batch_id": batches["batch_id"],
            "request_ids": {role: requests[role]["request_id"] for role in HELD_OUT_ROLES},
            "launch_declaration": config["launch"],
            "authority": AUTHORITY,
        }
        onboarding_id = hashlib.sha256(_bytes(scientific)).hexdigest()
        metadata = {**scientific, "onboarding_id": onboarding_id}
        launch = {
            "schema": "worldmodel.body-conditioned-training-launch-request.v1",
            "onboarding_id": onboarding_id,
            "batch_id": batches["batch_id"],
            "train_rows": batches["roles"]["train"]["rows"],
            "heldout_request_ids": {role: requests[role]["request_id"] for role in HELD_OUT_ROLES},
            "requested_device": config["launch"]["requested_device"],
            "seed": config["launch"]["seed"],
            "state": "awaiting_user_confirmation",
            "launch_eligible": False,
            "user_confirmation_received": False,
            "training_authority_granted": False,
            "blocking_conditions": [
                "explicit_user_confirmation_missing",
                "training_execution_not_authorized_by_round632",
            ],
            "next_required_boundary": "separately-authorized-training-execution",
        }
        status = {"prepared": True, "validated": True, "dry_run": True, "awaiting_user_confirmation": True, "training_executed": False, "physical_execution_authorized": False}
        (temp / "onboarding.json").write_bytes(_bytes(metadata))
        (temp / "training-launch.json").write_bytes(_bytes(launch))
        (temp / "status.json").write_bytes(_bytes(status))
        files = {p.relative_to(temp).as_posix(): _sha(p) for p in temp.rglob("*") if p.is_file()}
        manifest = {"schema": "worldmodel.body-conditioned-onboarding-manifest.v1", "onboarding_id": onboarding_id, "files": dict(sorted(files.items()))}
        (temp / "artifact_manifest.json").write_bytes(_bytes(manifest))
        temp.rename(output)
    except Exception:
        if temp.exists():
            shutil.rmtree(temp)
        raise
    return inspect_onboarding_package(output)


def inspect_onboarding_package(directory: Path) -> dict[str, Any]:
    directory = directory.resolve()
    metadata = _json(directory / "onboarding.json")
    status = _json(directory / "status.json")
    launch = _json(directory / "training-launch.json")
    manifest = _json(directory / "artifact_manifest.json")
    mapping = inspect_company_mapping(directory / "mapping")
    dataset = inspect_graph_dataset_package(directory / "dataset")
    targets = inspect_target_package(directory / "targets")
    batches = inspect_batch_package(directory / "batches")
    requests = {role: inspect_prediction_request(directory / "heldout" / role / "request") for role in HELD_OUT_ROLES}
    copied_config = _json(directory / "inputs" / "onboarding.json")
    load_loss_config(directory / "inputs" / "loss.json")
    files = {
        p.relative_to(directory).as_posix(): _sha(p)
        for p in directory.rglob("*")
        if p.is_file() and p.relative_to(directory).as_posix() != "artifact_manifest.json"
    }
    _reject(manifest != {"schema": "worldmodel.body-conditioned-onboarding-manifest.v1", "onboarding_id": metadata.get("onboarding_id"), "files": dict(sorted(files.items()))}, "onboarding manifest differs")
    scientific = {k: v for k, v in metadata.items() if k != "onboarding_id"}
    _reject(metadata.get("onboarding_id") != hashlib.sha256(_bytes(scientific)).hexdigest(), "onboarding identity differs")
    expected_source_digests = {
        "onboarding_json": _sha(directory / "inputs" / "onboarding.json"),
        "mapping_json": _sha(directory / "inputs" / "mapping.json"),
        "transitions_jsonl": _sha(directory / "inputs" / "transitions.jsonl"),
        "loss_json": _sha(directory / "inputs" / "loss.json"),
    }
    _reject(metadata.get("source_digests") != expected_source_digests, "onboarding source lineage differs")
    _reject(
        copied_config.get("schema") != SCHEMA
        or copied_config.get("authority") != AUTHORITY
        or copied_config.get("launch") != metadata.get("launch_declaration"),
        "copied onboarding declaration differs",
    )
    _reject((directory / "inputs" / "mapping.json").read_bytes() != (directory / "mapping" / "source_mapping.json").read_bytes(), "copied mapping lineage differs")
    copied_lines = (directory / "inputs" / "transitions.jsonl").read_text(encoding="utf-8").splitlines()
    _reject(not copied_lines or any(not line.strip() for line in copied_lines), "copied transitions differ")
    try:
        copied_receipts = [validate_transition_record(json.loads(line)).canonical_sha256 for line in copied_lines]
    except (json.JSONDecodeError, TypeError) as exc:
        raise ContractValidationError("copied transitions differ") from exc
    dataset_metadata = _json(directory / "dataset" / "dataset.json")
    _reject(copied_receipts != dataset_metadata.get("record_receipts"), "copied transition lineage differs")
    _reject(mapping["mapping_id"] != metadata.get("mapping_id") or dataset["dataset_id"] != metadata.get("dataset_id") or targets["target_id"] != metadata.get("target_id") or batches["batch_id"] != metadata.get("batch_id"), "onboarding stage lineage differs")
    _reject(any(requests[r]["batch_id"] != batches["batch_id"] for r in HELD_OUT_ROLES), "onboarding held-out lineage differs")
    expected_status = {"prepared": True, "validated": True, "dry_run": True, "awaiting_user_confirmation": True, "training_executed": False, "physical_execution_authorized": False}
    _reject(status != expected_status, "onboarding status differs")
    expected_launch = {
        "schema": "worldmodel.body-conditioned-training-launch-request.v1",
        "onboarding_id": metadata["onboarding_id"],
        "batch_id": batches["batch_id"],
        "train_rows": batches["roles"]["train"]["rows"],
        "heldout_request_ids": {role: requests[role]["request_id"] for role in HELD_OUT_ROLES},
        "requested_device": metadata["launch_declaration"]["requested_device"],
        "seed": metadata["launch_declaration"]["seed"],
        "state": "awaiting_user_confirmation",
        "launch_eligible": False,
        "user_confirmation_received": False,
        "training_authority_granted": False,
        "blocking_conditions": ["explicit_user_confirmation_missing", "training_execution_not_authorized_by_round632"],
        "next_required_boundary": "separately-authorized-training-execution",
    }
    _reject(launch != expected_launch, "onboarding launch boundary differs")
    return {"onboarding_id": metadata["onboarding_id"], "mapping_id": mapping["mapping_id"], "dataset_id": dataset["dataset_id"], "target_id": targets["target_id"], "batch_id": batches["batch_id"], "request_ids": {r: requests[r]["request_id"] for r in HELD_OUT_ROLES}, "status": status, "launch": launch}


__all__ = ["prepare_onboarding_package", "inspect_onboarding_package"]
