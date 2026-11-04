"""Physics-aware normalization statistics computed from train tensors only."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import torch
from safetensors.torch import load as safe_load, save as safe_save

from .body_conditioned_execution_bundle import inspect_execution_bundle
from .contracts import ContractValidationError


ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("body", "relation", "joint", "contact", "goal", "action", "duration_s", "analytic_next_body")
MASKS = {"body": "body_mask", "relation": "relation_mask", "joint": "joint_mask", "contact": "contact_mask", "goal": "goal_mask", "action": "action_mask", "analytic_next_body": "body_mask"}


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
        raise ContractValidationError("normalization JSON is unreadable") from exc
    _reject(not isinstance(value, dict), "normalization JSON root differs")
    return value


def _semantics(bundle: Path) -> dict[str, dict[str, list[Any]]]:
    mapping = _json(bundle / "mapping" / "compiled_mapping.json")
    actions = {item["index"]: item for item in mapping["action_channels"]}
    goals = {item["index"]: item for item in mapping["goal_channels"]}
    action_names = [actions[i]["name"] if i in actions else f"reserved_action_{i}" for i in range(32)]
    action_units = [actions[i]["unit"] if i in actions else "unused" for i in range(32)]
    action_eligible = [bool(actions[i]["enabled"]) if i in actions else False for i in range(32)]
    goal_names = [goals[i]["name"] if i in goals else f"reserved_goal_{i}" for i in range(16)]
    goal_units = [goals[i]["unit"] if i in goals else "unused" for i in range(16)]
    goal_eligible = [bool(goals[i]["enabled"]) if i in goals else False for i in range(16)]
    body_names = ["position_x", "position_y", "position_z", "quaternion_x", "quaternion_y", "quaternion_z", "quaternion_w", "linear_velocity_x", "linear_velocity_y", "linear_velocity_z", "angular_velocity_x", "angular_velocity_y", "angular_velocity_z", "mass", "inertia_xx", "inertia_xy", "inertia_xz", "inertia_yy", "inertia_yz", "inertia_zz", "geometry_0", "geometry_1", "geometry_2", "geometry_3"]
    body_units = ["m"] * 3 + ["unitless"] * 4 + ["m/s"] * 3 + ["rad/s"] * 3 + ["kg"] + ["kg*m^2"] * 6 + ["opaque-geometry-summary"] * 4
    body_eligible = [True] * 3 + [False] * 4 + [True] * 13 + [False] * 4
    relation_names = ["relative_position_x", "relative_position_y", "relative_position_z", "relative_quaternion_x", "relative_quaternion_y", "relative_quaternion_z", "relative_quaternion_w", "relative_linear_velocity_x", "relative_linear_velocity_y", "relative_linear_velocity_z", "relative_angular_velocity_x", "relative_angular_velocity_y", "relative_angular_velocity_z"]
    relation_units = ["m"] * 3 + ["unitless"] * 4 + ["m/s"] * 3 + ["rad/s"] * 3
    relation_eligible = [True] * 3 + [False] * 4 + [True] * 6
    joint_names = ["axis_x", "axis_y", "axis_z", "position", "velocity", "effort", "lower", "upper", "velocity_limit", "effort_limit"]
    joint_units = ["unitless"] * 3 + ["rad", "rad/s", "N*m", "rad", "rad", "rad/s", "N*m"]
    joint_eligible = [False] * 3 + [True] * 7
    contact_names = ["point_x", "point_y", "point_z", "normal_x", "normal_y", "normal_z", "gap", "relative_velocity_x", "relative_velocity_y", "relative_velocity_z", "impulse_x", "impulse_y", "impulse_z", "friction"]
    contact_units = ["m"] * 3 + ["unitless"] * 3 + ["m"] + ["m/s"] * 3 + ["N*s"] * 3 + ["unitless"]
    contact_eligible = [True] * 3 + [False] * 3 + [True] * 8
    state_names = body_names[:13]
    state_units = body_units[:13]
    state_eligible = body_eligible[:13]
    return {
        "body": {"names": body_names, "units": body_units, "eligible": body_eligible},
        "relation": {"names": relation_names, "units": relation_units, "eligible": relation_eligible},
        "joint": {"names": joint_names, "units": joint_units, "eligible": joint_eligible},
        "contact": {"names": contact_names, "units": contact_units, "eligible": contact_eligible},
        "goal": {"names": goal_names, "units": goal_units, "eligible": goal_eligible},
        "action": {"names": action_names, "units": action_units, "eligible": action_eligible},
        "duration_s": {"names": ["duration"], "units": ["s"], "eligible": [True]},
        "analytic_next_body": {"names": state_names, "units": state_units, "eligible": state_eligible},
    }


def _compute(bundle: Path) -> tuple[dict[str, torch.Tensor], dict[str, Any]]:
    train = safe_load((bundle / "train.safetensors").read_bytes())
    semantics = _semantics(bundle)
    statistics: dict[str, torch.Tensor] = {}
    summary: dict[str, Any] = {}
    for field in FIELDS:
        values = train["input__" + field].to(torch.float64)
        width = values.shape[-1]
        if field == "duration_s":
            valid = torch.ones_like(values, dtype=torch.bool)
        else:
            mask = train["input__" + MASKS[field]]
            valid = mask.unsqueeze(-1).expand_as(values) if values.ndim == 3 else mask
        means = torch.zeros(width, dtype=torch.float64)
        scales = torch.ones(width, dtype=torch.float64)
        counts = torch.zeros(width, dtype=torch.int64)
        normalize = torch.zeros(width, dtype=torch.bool)
        constant = torch.zeros(width, dtype=torch.bool)
        eligible = torch.tensor(semantics[field]["eligible"], dtype=torch.bool)
        _reject(eligible.numel() != width, "normalization semantic width differs")
        for index in range(width):
            selected = values[..., index][valid[..., index]]
            counts[index] = selected.numel()
            if selected.numel():
                means[index] = selected.mean()
                variance = ((selected - means[index]) ** 2).mean()
                if variance > 0:
                    scales[index] = torch.sqrt(variance)
                    normalize[index] = eligible[index]
                else:
                    constant[index] = True
        statistics[field + "__mean"] = means
        statistics[field + "__scale"] = scales
        statistics[field + "__count"] = counts
        statistics[field + "__normalize_mask"] = normalize
        statistics[field + "__constant_mask"] = constant
        summary[field] = {**semantics[field], "width": width, "masked_by": MASKS.get(field, "all_train_rows")}
    return statistics, summary


def build_train_normalization(bundle_directory: Path, output_directory: Path) -> dict[str, Any]:
    bundle_directory = bundle_directory.resolve()
    bundle = inspect_execution_bundle(bundle_directory)
    tensors, fields = _compute(bundle_directory)
    payload = safe_save(dict(sorted(tensors.items())))
    scientific = {"schema": "worldmodel.body-conditioned-train-normalization.v1", "bundle_id": bundle["bundle_id"], "batch_id": bundle["batch_id"], "train_record_receipts": bundle["train_record_receipts"], "train_rows": bundle["train_rows"], "fields": fields, "statistics_sha256": hashlib.sha256(payload).hexdigest(), "policy": {"source_role": "train", "heldout_roles_accessed_for_statistics": [], "variance": "population", "zero_variance": "identity-scale-and-not-normalized", "protected_manifolds": ["quaternion", "joint-axis", "contact-normal", "opaque-geometry-summary"]}}
    normalization_id = hashlib.sha256(_bytes(scientific)).hexdigest()
    metadata = {**scientific, "normalization_id": normalization_id}
    status = {"train_only": True, "heldout_rows_consumed": 0, "training_executed": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    output = output_directory.resolve()
    _reject(output != ROOT and ROOT not in output.parents, "normalization output escapes workspace")
    _reject(output.exists(), "normalization output already exists")
    temp = output.with_name(output.name + ".tmp-" + normalization_id[:16])
    _reject(temp.exists(), "normalization temporary output exists")
    try:
        temp.mkdir(parents=True)
        (temp / "statistics.safetensors").write_bytes(payload)
        (temp / "normalization.json").write_bytes(_bytes(metadata))
        (temp / "status.json").write_bytes(_bytes(status))
        files = {p.name: _sha(p) for p in temp.iterdir() if p.is_file()}
        (temp / "artifact_manifest.json").write_bytes(_bytes({"schema": "worldmodel.body-conditioned-train-normalization-manifest.v1", "normalization_id": normalization_id, "files": files}))
        temp.rename(output)
    except Exception:
        if temp.exists():
            shutil.rmtree(temp)
        raise
    return inspect_train_normalization(output, bundle_directory)


def inspect_train_normalization(directory: Path, bundle_directory: Path) -> dict[str, Any]:
    directory = directory.resolve()
    bundle_directory = bundle_directory.resolve()
    bundle = inspect_execution_bundle(bundle_directory)
    metadata = _json(directory / "normalization.json")
    status = _json(directory / "status.json")
    manifest = _json(directory / "artifact_manifest.json")
    files = {p.name: _sha(p) for p in directory.iterdir() if p.is_file() and p.name != "artifact_manifest.json"}
    _reject(manifest != {"schema": "worldmodel.body-conditioned-train-normalization-manifest.v1", "normalization_id": metadata.get("normalization_id"), "files": files}, "normalization manifest differs")
    try:
        tensors = safe_load((directory / "statistics.safetensors").read_bytes())
    except Exception as exc:
        raise ContractValidationError("normalization SafeTensors is unreadable") from exc
    expected_tensors, expected_fields = _compute(bundle_directory)
    _reject(set(tensors) != set(expected_tensors) or any(not torch.equal(tensors[k], expected_tensors[k]) for k in tensors), "normalization statistics differ from train tensors")
    scientific = {k: v for k, v in metadata.items() if k != "normalization_id"}
    _reject(metadata.get("normalization_id") != hashlib.sha256(_bytes(scientific)).hexdigest() or metadata.get("statistics_sha256") != _sha(directory / "statistics.safetensors"), "normalization identity differs")
    _reject(metadata.get("bundle_id") != bundle["bundle_id"] or metadata.get("batch_id") != bundle["batch_id"] or metadata.get("train_record_receipts") != bundle["train_record_receipts"] or metadata.get("train_rows") != bundle["train_rows"] or metadata.get("fields") != expected_fields, "normalization lineage differs")
    expected_status = {"train_only": True, "heldout_rows_consumed": 0, "training_executed": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    _reject(status != expected_status or metadata.get("policy", {}).get("heldout_roles_accessed_for_statistics") != [], "normalization role or authority differs")
    return {"normalization_id": metadata["normalization_id"], "bundle_id": metadata["bundle_id"], "batch_id": metadata["batch_id"], "train_rows": metadata["train_rows"], "fields": metadata["fields"], "tensor_count": len(tensors), "status": status}


__all__ = ["build_train_normalization", "inspect_train_normalization"]
