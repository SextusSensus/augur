"""Tensorize canonical paired-intervention trajectories without user loader code."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError

FIELDS = {"schema", "tensorizer_id", "lineage", "layout", "semantics", "authority"}
LAYOUT = {
    "group_axis": "causal_group", "branch_axis": "intervention_branch",
    "history_axis": "history_step", "action_axis": "action_step",
    "horizon_axis": "prediction_horizon", "state_axis": "state_component",
    "event_axis": "event_component", "action_component_axis": "action_component",
    "padding": "right-zero-with-explicit-mask", "dtype": "float64-reference",
}
SEMANTICS = {
    "state_components": ["position", "orientation", "linear_velocity", "angular_velocity"],
    "event_components": ["contact_state", "constraint_state"], "action_width": 3,
    "horizons": [1, 4, 8], "body_indexing": "sorted-unique-embodiment-id",
    "causal_pairing": "same-group-two-distinct-interventions",
    "finite_values_required": True, "si_state_units_required": True,
}
AUTHORITY = {
    "platform_owned": True, "user_loader_code_required": False, "compile_only": True,
    "training_execution_permitted": False, "optimizer_steps_permitted": False,
    "checkpoint_writes_permitted": False, "hardware_dispatch_permitted": False,
    "deployment_approved": False, "physical_execution_authorized": False,
}


def reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("tensorizer input is unreadable") from exc
    reject(not isinstance(value, dict), "tensorizer input root differs")
    return value


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def finite_vector(value: Any, width: int, label: str) -> list[float]:
    reject(not isinstance(value, list) or len(value) != width, label + " width differs")
    reject(any(isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(float(item)) for item in value), label + " values differ")
    return [float(item) for item in value]


def validate_tensorizer(raw: Mapping[str, Any], architecture: Mapping[str, Any], batch: Mapping[str, Any]) -> dict[str, Any]:
    reject(not isinstance(raw, Mapping) or set(raw) != FIELDS, "tensorizer fields differ")
    reject(raw.get("schema") != "worldmodel.canonical-revision-trajectory-tensorizer.v1" or raw.get("tensorizer_id") != "canonical-revision-trajectory-tensorizer-v1", "tensorizer identity differs")
    lineage = raw.get("lineage")
    reject(not isinstance(lineage, Mapping) or set(lineage) != {"builtin_architecture_id", "revision_batch_id"}, "tensorizer lineage fields differ")
    reject(lineage.get("builtin_architecture_id") != architecture.get("builtin_architecture_id"), "tensorizer architecture lineage differs")
    reject(lineage.get("revision_batch_id") != batch.get("revision_batch_id"), "tensorizer batch lineage differs")
    reject(architecture.get("actual_training_executed") is not False or batch.get("actual_training_executed") is not False, "tensorizer upstream training state differs")
    reject(raw.get("layout") != LAYOUT or raw.get("semantics") != SEMANTICS or raw.get("authority") != AUTHORITY, "tensorizer contract differs")
    reject(batch.get("state_components") != SEMANTICS["state_components"] + SEMANTICS["event_components"], "batch components differ")
    reject(batch.get("horizon_steps") != SEMANTICS["horizons"] or batch.get("action_width") != 3, "batch dimensions differ")
    groups = batch.get("causal_groups")
    reject(not isinstance(groups, list) or not groups, "tensorizer groups differ")
    return dict(raw)


def compile_tensors(raw: Mapping[str, Any], architecture: Mapping[str, Any], batch: Mapping[str, Any]) -> dict[str, Any]:
    tensorizer = validate_tensorizer(raw, architecture, batch)
    groups = batch["causal_groups"]
    body_vocabulary = sorted({str(group.get("embodiment_id")) for group in groups})
    reject(len(body_vocabulary) > int(architecture["dimensions"]["maximum_body_count"]), "body vocabulary exceeds architecture")
    max_history = max(len(group.get("history", [])) for group in groups)
    max_actions = max(len(branch.get("actions", [])) for group in groups for branch in group.get("branches", []))
    group_ids: list[str] = []
    branch_ids: list[list[str]] = []
    body_indices: list[int] = []
    history_state: list[list[list[float]]] = []
    history_event: list[list[list[float]]] = []
    history_mask: list[list[bool]] = []
    actions: list[list[list[list[float]]]] = []
    action_mask: list[list[list[bool]]] = []
    target_state: list[list[list[list[float]]]] = []
    target_event: list[list[list[list[float]]]] = []
    target_mask: list[list[list[bool]]] = []
    causal_pairs: list[list[list[int]]] = []
    for group_index, group in enumerate(groups):
        group_id = group.get("causal_group_id")
        reject(not isinstance(group_id, str) or not group_id, "causal group id differs")
        branches = group.get("branches")
        reject(not isinstance(branches, list) or len(branches) != 2 or branches[0].get("intervention") == branches[1].get("intervention"), "causal pair differs")
        group_ids.append(group_id)
        body_indices.append(body_vocabulary.index(str(group["embodiment_id"])))
        valid_history = group.get("history_valid")
        reject(not isinstance(valid_history, list) or len(valid_history) != len(group.get("history", [])) or any(not isinstance(item, bool) for item in valid_history), "history mask differs")
        state_rows, event_rows = [], []
        for row in group["history"]:
            vector = finite_vector(row, 6, "history")
            state_rows.append(vector[:4]); event_rows.append(vector[4:])
        while len(state_rows) < max_history:
            state_rows.append([0.0] * 4); event_rows.append([0.0] * 2); valid_history.append(False)
        history_state.append(state_rows); history_event.append(event_rows); history_mask.append(list(valid_history))
        group_branch_ids, group_actions, group_action_masks = [], [], []
        group_targets, group_events, group_target_masks = [], [], []
        for branch in branches:
            branch_id = branch.get("branch_id")
            reject(not isinstance(branch_id, str) or not branch_id, "branch id differs")
            group_branch_ids.append(branch_id)
            branch_actions = [finite_vector(row, 3, "action") for row in branch.get("actions", [])]
            branch_action_mask = branch.get("action_valid")
            reject(not isinstance(branch_action_mask, list) or len(branch_action_mask) != len(branch_actions) or any(not isinstance(item, bool) for item in branch_action_mask), "action mask differs")
            while len(branch_actions) < max_actions:
                branch_actions.append([0.0] * 3); branch_action_mask.append(False)
            targets = [finite_vector(row, 6, "target") for row in branch.get("targets", [])]
            target_valid = branch.get("target_valid")
            reject(len(targets) != 3 or not isinstance(target_valid, list) or len(target_valid) != 3 or any(not isinstance(item, bool) for item in target_valid), "target mask differs")
            group_actions.append(branch_actions); group_action_masks.append(list(branch_action_mask))
            group_targets.append([row[:4] for row in targets]); group_events.append([row[4:] for row in targets]); group_target_masks.append(list(target_valid))
        reject(len(set(group_branch_ids)) != 2, "branch ids are not unique")
        branch_ids.append(group_branch_ids); actions.append(group_actions); action_mask.append(group_action_masks)
        target_state.append(group_targets); target_event.append(group_events); target_mask.append(group_target_masks)
        causal_pairs.append([[group_index, 0], [group_index, 1]])
    tensors = {
        "schema": "worldmodel.canonical-revision-trajectory-tensors.v1",
        "tensorizer_id": tensorizer["tensorizer_id"], "builtin_architecture_id": architecture["builtin_architecture_id"],
        "revision_batch_id": batch["revision_batch_id"], "dataset_id": batch["dataset_id"],
        "step_seconds": float(batch["step_seconds"]), "horizons": list(batch["horizon_steps"]),
        "body_vocabulary": body_vocabulary, "group_ids": group_ids, "branch_ids": branch_ids,
        "body_indices": body_indices, "causal_pairs": causal_pairs,
        "history_state": history_state, "history_event": history_event, "history_mask": history_mask,
        "actions": actions, "action_mask": action_mask,
        "target_state": target_state, "target_event": target_event, "target_mask": target_mask,
        "shapes": {
            "history_state": [len(groups), max_history, 4], "history_event": [len(groups), max_history, 2],
            "actions": [len(groups), 2, max_actions, 3], "target_state": [len(groups), 2, 3, 4],
            "target_event": [len(groups), 2, 3, 2], "causal_pairs": [len(groups), 2, 2],
        },
        "user_loader_code_required": False, "user_callback_count": 0,
        "training_calls": 0, "optimizer_steps": 0, "checkpoint_writes": 0,
        "actual_training_executed": False, "hardware_dispatch_performed": False,
        "deployment_approved": False, "physical_execution_authorized": False,
    }
    tensors["canonical_tensor_bundle_id"] = hashlib.sha256(canonical(tensors)).hexdigest()
    return tensors


def build_tensors(source: Path, architecture_path: Path, batch_path: Path, output: Path) -> dict[str, Any]:
    compiled = compile_tensors(load(source), load(architecture_path), load(batch_path))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as directory:
        temporary = Path(directory); artifact = temporary / "canonical_tensors.json"
        artifact.write_bytes(canonical(compiled))
        manifest = {"schema": "worldmodel.canonical-revision-trajectory-tensor-package.v1", "canonical_tensor_bundle_id": compiled["canonical_tensor_bundle_id"], "files": {"canonical_tensors.json": sha(artifact)}}
        (temporary / "artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists(): shutil.rmtree(output)
        shutil.copytree(temporary, output)
    return inspect_tensors(output, source, architecture_path, batch_path)


def inspect_tensors(package: Path, source: Path, architecture_path: Path, batch_path: Path) -> dict[str, Any]:
    manifest, artifact = load(package / "artifact_manifest.json"), load(package / "canonical_tensors.json")
    reject(manifest.get("schema") != "worldmodel.canonical-revision-trajectory-tensor-package.v1" or set(manifest.get("files", {})) != {"canonical_tensors.json"}, "tensor package manifest differs")
    reject(manifest["files"]["canonical_tensors.json"] != sha(package / "canonical_tensors.json"), "tensor package hash differs")
    expected = compile_tensors(load(source), load(architecture_path), load(batch_path))
    reject(artifact != expected or manifest.get("canonical_tensor_bundle_id") != expected["canonical_tensor_bundle_id"], "tensor package identity differs")
    return {"package": manifest, "tensors": artifact}


__all__ = ["build_tensors", "compile_tensors", "inspect_tensors", "validate_tensorizer"]
