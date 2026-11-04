"""Target-hidden prediction requests and metric-only held-out evaluation."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
from pathlib import Path
from typing import Any

import torch
from safetensors.torch import load as safe_load, save as safe_save

from .body_conditioned_batch_collation import (
    INPUTS,
    inspect_batch_package,
    load_role_batch,
)
from .contracts import ContractValidationError


ROOT = Path(__file__).resolve().parents[1]
HELD_OUT_ROLES = ("validation", "calibration", "test")
PREDICTION_FIELDS = (
    "next_body",
    "body_contact_logits",
    "contact_mode_logits",
    "constraint_violation_logits",
    "feasibility_logit",
    "aleatoric_scale",
)
ROLE_PURPOSES = {
    "validation": "checkpoint-selection-metrics-only",
    "calibration": "calibration-only-after-selection",
    "test": "final-metrics-only",
}


def _bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("held-out package JSON is unreadable") from exc
    _reject(not isinstance(value, dict), "held-out package JSON root differs")
    return value


def _safe_tensors(path: Path, label: str) -> dict[str, torch.Tensor]:
    try:
        tensors = safe_load(path.read_bytes())
    except Exception as exc:
        raise ContractValidationError(f"{label} SafeTensors is unreadable") from exc
    _reject(
        any(torch.is_floating_point(value) and not bool(torch.isfinite(value).all()) for value in tensors.values()),
        f"{label} contains non-finite values",
    )
    return tensors


def _output_path(path: Path) -> Path:
    path = path.resolve()
    _reject(path != ROOT and ROOT not in path.parents, "held-out output escapes workspace")
    _reject(path.exists(), "held-out output already exists")
    return path


def _write_package(output: Path, stem: str, metadata: dict[str, Any], tensors: dict[str, torch.Tensor]) -> None:
    identity_field = f"{stem}_id"
    scientific = dict(metadata)
    identity = hashlib.sha256(_bytes(scientific)).hexdigest()
    metadata = {**scientific, identity_field: identity}
    payload = safe_save(dict(sorted(tensors.items())))
    metadata[f"{stem}_tensors_sha256"] = hashlib.sha256(payload).hexdigest()
    # The tensor digest is semantic metadata, so close the identity over it too.
    scientific = {k: v for k, v in metadata.items() if k != identity_field}
    metadata[identity_field] = hashlib.sha256(_bytes(scientific)).hexdigest()
    temp = output.with_name(output.name + ".tmp-" + metadata[identity_field][:16])
    _reject(temp.exists(), "held-out temporary output exists")
    try:
        temp.mkdir(parents=True)
        (temp / f"{stem}.safetensors").write_bytes(payload)
        (temp / f"{stem}.json").write_bytes(_bytes(metadata))
        status = {
            "target_access": False,
            "raw_targets_exposed": False,
            "training_executed": False,
            "physical_execution_authorized": False,
        }
        (temp / "status.json").write_bytes(_bytes(status))
        files = {p.name: _sha(p) for p in temp.iterdir() if p.is_file()}
        manifest = {
            "schema": f"worldmodel.body-conditioned-{stem}-manifest.v1",
            identity_field: metadata[identity_field],
            "files": files,
        }
        (temp / "artifact_manifest.json").write_bytes(_bytes(manifest))
        temp.rename(output)
    except Exception:
        if temp.exists():
            shutil.rmtree(temp)
        raise


def _inspect_tensor_package(directory: Path, stem: str, expected_fields: set[str]) -> tuple[dict[str, Any], dict[str, torch.Tensor]]:
    directory = directory.resolve()
    metadata = _load_json(directory / f"{stem}.json")
    status = _load_json(directory / "status.json")
    manifest = _load_json(directory / "artifact_manifest.json")
    identity_field = f"{stem}_id"
    files = {p.name: _sha(p) for p in directory.iterdir() if p.is_file() and p.name != "artifact_manifest.json"}
    _reject(
        manifest != {
            "schema": f"worldmodel.body-conditioned-{stem}-manifest.v1",
            identity_field: metadata.get(identity_field),
            "files": files,
        },
        f"{stem} manifest differs",
    )
    tensors = _safe_tensors(directory / f"{stem}.safetensors", stem)
    _reject(set(tensors) != expected_fields, f"{stem} tensor fields differ")
    _reject(metadata.get(f"{stem}_tensors_sha256") != _sha(directory / f"{stem}.safetensors"), f"{stem} tensor digest differs")
    scientific = {k: v for k, v in metadata.items() if k != identity_field}
    _reject(metadata.get(identity_field) != hashlib.sha256(_bytes(scientific)).hexdigest(), f"{stem} identity differs")
    _reject(
        status != {
            "target_access": False,
            "raw_targets_exposed": False,
            "training_executed": False,
            "physical_execution_authorized": False,
        },
        f"{stem} status differs",
    )
    return metadata, tensors


def prepare_prediction_request(batch_package: Path, role: str, output_directory: Path) -> dict[str, Any]:
    _reject(role not in HELD_OUT_ROLES, "prediction requests are held-out only")
    batch = inspect_batch_package(batch_package)
    inputs, _ = load_role_batch(batch_package, role)
    fields = set(INPUTS) | {"analytic_next_body"}
    _reject(set(inputs) != fields, "prediction request input fields differ")
    tensors = {name: value.contiguous() for name, value in inputs.items()}
    metadata = {
        "schema": "worldmodel.body-conditioned-request.v1",
        "batch_id": batch["batch_id"],
        "role": role,
        "purpose": ROLE_PURPOSES[role],
        "record_receipts": batch["roles"][role]["record_receipts"],
        "rows": batch["roles"][role]["rows"],
        "input_fields": sorted(fields),
        "tensor_shapes": {k: list(v.shape) for k, v in tensors.items()},
        "policy": {
            "fit_allowed": False,
            "checkpoint_selection_allowed": role == "validation",
            "calibration_allowed": role == "calibration",
            "hyperparameter_selection_allowed": False,
            "final_reporting_only": role == "test",
        },
    }
    output = _output_path(output_directory)
    _write_package(output, "request", metadata, tensors)
    return inspect_prediction_request(output)


def inspect_prediction_request(directory: Path) -> dict[str, Any]:
    fields = set(INPUTS) | {"analytic_next_body"}
    metadata, tensors = _inspect_tensor_package(directory, "request", fields)
    _reject(metadata.get("role") not in HELD_OUT_ROLES, "request role differs")
    _reject(metadata.get("purpose") != ROLE_PURPOSES[metadata["role"]], "request purpose differs")
    _reject(metadata.get("input_fields") != sorted(fields), "request input declaration differs")
    _reject(any("target" in key.lower() for key in metadata), "request exposes target metadata")
    _reject(metadata.get("rows") != next(iter(tensors.values())).shape[0], "request row count differs")
    _reject(any(list(value.shape) != metadata["tensor_shapes"].get(name) for name, value in tensors.items()), "request tensor shape differs")
    expected_policy = {
        "fit_allowed": False,
        "checkpoint_selection_allowed": metadata["role"] == "validation",
        "calibration_allowed": metadata["role"] == "calibration",
        "hyperparameter_selection_allowed": False,
        "final_reporting_only": metadata["role"] == "test",
    }
    _reject(metadata.get("policy") != expected_policy, "request role policy differs")
    return metadata


def load_prediction_request(directory: Path) -> tuple[dict[str, Any], dict[str, torch.Tensor]]:
    metadata = inspect_prediction_request(directory)
    tensors = _safe_tensors(directory.resolve() / "request.safetensors", "request")
    return metadata, tensors


def analytic_baseline_predictions(request_directory: Path) -> dict[str, torch.Tensor]:
    """Create an untrained analytic baseline using request inputs only."""
    request, inputs = load_prediction_request(request_directory)
    rows = request["rows"]
    body_mask = inputs["body_mask"]
    contact_mask = inputs["contact_mask"]
    device = inputs["analytic_next_body"].device
    predictions = {
        "next_body": inputs["analytic_next_body"].clone(),
        "body_contact_logits": torch.zeros((rows, 16, 3), dtype=torch.float32, device=device),
        "contact_mode_logits": torch.zeros((rows, 32, 3), dtype=torch.float32, device=device),
        "constraint_violation_logits": torch.zeros((rows, 16, 4), dtype=torch.float32, device=device),
        "feasibility_logit": torch.zeros((rows, 1), dtype=torch.float32, device=device),
        "aleatoric_scale": body_mask.unsqueeze(-1).expand(-1, -1, 12).to(torch.float32),
    }
    # Explicitly preserve padding invariants even if an upstream proposal is malformed.
    predictions["next_body"][~body_mask] = 0
    predictions["contact_mode_logits"][~contact_mask] = 0
    return predictions


def submit_predictions(request_directory: Path, predictions: dict[str, torch.Tensor], output_directory: Path) -> dict[str, Any]:
    request, inputs = load_prediction_request(request_directory)
    _reject(set(predictions) != set(PREDICTION_FIELDS), "prediction fields differ")
    rows = request["rows"]
    shapes = {
        "next_body": [rows, 16, 13],
        "body_contact_logits": [rows, 16, 3],
        "contact_mode_logits": [rows, 32, 3],
        "constraint_violation_logits": [rows, 16, 4],
        "feasibility_logit": [rows, 1],
        "aleatoric_scale": [rows, 16, 12],
    }
    _reject(any(list(predictions[k].shape) != shapes[k] for k in PREDICTION_FIELDS), "prediction shapes differ")
    _reject(any(not torch.is_floating_point(predictions[k]) for k in PREDICTION_FIELDS), "prediction dtypes differ")
    _reject(any(not bool(torch.isfinite(predictions[k]).all()) for k in PREDICTION_FIELDS), "predictions contain non-finite values")
    body_mask = inputs["body_mask"]
    quaternion = predictions["next_body"][..., 3:7]
    _reject(not bool(torch.allclose(torch.linalg.vector_norm(quaternion[body_mask], dim=-1), torch.ones_like(torch.linalg.vector_norm(quaternion[body_mask], dim=-1)), atol=1e-5)), "predicted quaternions are not normalized")
    _reject(bool((predictions["aleatoric_scale"][body_mask] <= 0).any()), "aleatoric scales must be positive")
    for name in ("next_body", "body_contact_logits", "constraint_violation_logits", "aleatoric_scale"):
        _reject(not bool(torch.all(predictions[name][~body_mask] == 0)), "padded body predictions must be zero")
    contact_mask = inputs["contact_mask"]
    _reject(not bool(torch.all(predictions["contact_mode_logits"][~contact_mask] == 0)), "padded contact predictions must be zero")
    tensors = {k: predictions[k].detach().cpu().contiguous() for k in PREDICTION_FIELDS}
    metadata = {
        "schema": "worldmodel.body-conditioned-submission.v1",
        "request_id": request["request_id"],
        "batch_id": request["batch_id"],
        "role": request["role"],
        "purpose": request["purpose"],
        "record_receipts": request["record_receipts"],
        "rows": rows,
        "prediction_fields": list(PREDICTION_FIELDS),
        "tensor_shapes": shapes,
    }
    output = _output_path(output_directory)
    _write_package(output, "submission", metadata, tensors)
    return inspect_prediction_submission(output)


def inspect_prediction_submission(directory: Path) -> dict[str, Any]:
    metadata, tensors = _inspect_tensor_package(directory, "submission", set(PREDICTION_FIELDS))
    _reject(metadata.get("role") not in HELD_OUT_ROLES or metadata.get("purpose") != ROLE_PURPOSES.get(metadata.get("role")), "submission role differs")
    _reject(metadata.get("prediction_fields") != list(PREDICTION_FIELDS), "submission field declaration differs")
    _reject(any(list(tensors[k].shape) != metadata["tensor_shapes"].get(k) for k in tensors), "submission tensor shape differs")
    return metadata


def _rmse(prediction: torch.Tensor, target: torch.Tensor, mask: torch.Tensor) -> float:
    values = (prediction - target).square()[mask]
    return float(torch.sqrt(values.mean()).item())


def _accuracy(logits: torch.Tensor, target: torch.Tensor, mask: torch.Tensor) -> float:
    return float((logits.argmax(dim=-1)[mask] == target[mask]).float().mean().item())


def evaluate_submission(request_directory: Path, submission_directory: Path, batch_package: Path, output_file: Path) -> dict[str, Any]:
    request, inputs = load_prediction_request(request_directory)
    submission = inspect_prediction_submission(submission_directory)
    predictions = _safe_tensors(submission_directory.resolve() / "submission.safetensors", "submission")
    batch = inspect_batch_package(batch_package)
    keys = ("request_id", "batch_id", "role", "purpose", "record_receipts", "rows")
    _reject(any(submission.get(k) != request.get(k) for k in keys), "submission and request lineage differ")
    _reject(batch["batch_id"] != request["batch_id"], "evaluation batch lineage differs")
    _reject(batch["roles"][request["role"]]["record_receipts"] != request["record_receipts"], "evaluation receipts differ")
    body_mask = inputs["body_mask"]
    contact_mask = inputs["contact_mask"]
    quaternion = predictions["next_body"][..., 3:7]
    norms = torch.linalg.vector_norm(quaternion[body_mask], dim=-1)
    _reject(not bool(torch.allclose(norms, torch.ones_like(norms), atol=1e-5)), "submitted quaternions are not normalized")
    _reject(bool((predictions["aleatoric_scale"][body_mask] <= 0).any()), "submitted aleatoric scales must be positive")
    for name in ("next_body", "body_contact_logits", "constraint_violation_logits", "aleatoric_scale"):
        _reject(not bool(torch.all(predictions[name][~body_mask] == 0)), "submitted padded body values differ")
    _reject(not bool(torch.all(predictions["contact_mode_logits"][~contact_mask] == 0)), "submitted padded contact values differ")
    _, targets = load_role_batch(batch_package, request["role"])
    component_mask = body_mask.unsqueeze(-1)
    predicted_q = predictions["next_body"][..., 3:7]
    target_q = targets["next_body_target"][..., 3:7]
    dots = torch.abs((predicted_q * target_q).sum(dim=-1)).clamp(0.0, 1.0)
    orientation = 2.0 * torch.acos(dots[body_mask])
    metrics = {
        "position_rmse_m": _rmse(predictions["next_body"][..., 0:3], targets["next_body_target"][..., 0:3], component_mask.expand(-1, -1, 3)),
        "orientation_geodesic_mean_rad": float(orientation.mean().item()),
        "linear_velocity_rmse_m_per_s": _rmse(predictions["next_body"][..., 7:10], targets["next_body_target"][..., 7:10], component_mask.expand(-1, -1, 3)),
        "angular_velocity_rmse_rad_per_s": _rmse(predictions["next_body"][..., 10:13], targets["next_body_target"][..., 10:13], component_mask.expand(-1, -1, 3)),
        "body_contact_accuracy": _accuracy(predictions["body_contact_logits"], targets["body_contact_target"], body_mask),
        "contact_mode_accuracy": _accuracy(predictions["contact_mode_logits"], targets["contact_mode_target"], contact_mask),
        "constraint_violation_binary_accuracy": float(((predictions["constraint_violation_logits"] >= 0).to(torch.int64)[component_mask.expand(-1, -1, 4)] == targets["constraint_violation_target"][component_mask.expand(-1, -1, 4)]).float().mean().item()),
        "feasibility_binary_accuracy": float(((predictions["feasibility_logit"] >= 0).to(torch.int64) == targets["feasibility_target"]).float().mean().item()),
        "evaluated_rows": int(request["rows"]),
    }
    _reject(any(isinstance(value, float) and not math.isfinite(value) for value in metrics.values()), "evaluation metrics are non-finite")
    report = {
        "schema": "worldmodel.body-conditioned-metric-report.v1",
        "request_id": request["request_id"],
        "submission_id": submission["submission_id"],
        "batch_id": request["batch_id"],
        "role": request["role"],
        "purpose": request["purpose"],
        "metrics": metrics,
        "access": {
            "raw_targets_returned": False,
            "raw_predictions_returned": False,
            "fit_allowed": False,
            "checkpoint_selection_allowed": request["role"] == "validation",
            "calibration_allowed": request["role"] == "calibration",
            "hyperparameter_selection_allowed": False,
            "final_reporting_only": request["role"] == "test",
        },
        "authority": {
            "training_executed": False,
            "simulation_eligible": False,
            "hardware_approved": False,
            "execution_authorized": False,
        },
    }
    scientific = dict(report)
    report["report_id"] = hashlib.sha256(_bytes(scientific)).hexdigest()
    output_file = output_file.resolve()
    _reject(output_file != ROOT and ROOT not in output_file.parents, "metric report escapes workspace")
    _reject(output_file.exists(), "metric report already exists")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_bytes(_bytes(report))
    return inspect_metric_report(output_file)


def inspect_metric_report(path: Path) -> dict[str, Any]:
    report = _load_json(path.resolve())
    scientific = {k: v for k, v in report.items() if k != "report_id"}
    _reject(report.get("report_id") != hashlib.sha256(_bytes(scientific)).hexdigest(), "metric report identity differs")
    _reject(report.get("role") not in HELD_OUT_ROLES or report.get("purpose") != ROLE_PURPOSES.get(report.get("role")), "metric report role differs")
    _reject(set(report.get("metrics", {})) != {"position_rmse_m", "orientation_geodesic_mean_rad", "linear_velocity_rmse_m_per_s", "angular_velocity_rmse_rad_per_s", "body_contact_accuracy", "contact_mode_accuracy", "constraint_violation_binary_accuracy", "feasibility_binary_accuracy", "evaluated_rows"}, "metric report fields differ")
    serialized = json.dumps(report, sort_keys=True).lower()
    _reject(any(token in serialized for token in ('"targets"', 'next_body_target', 'residual_target', 'checkpoint_id', 'hyperparameters":')), "metric report leaks forbidden material")
    return report


__all__ = [
    "HELD_OUT_ROLES",
    "PREDICTION_FIELDS",
    "prepare_prediction_request",
    "inspect_prediction_request",
    "load_prediction_request",
    "analytic_baseline_predictions",
    "submit_predictions",
    "inspect_prediction_submission",
    "evaluate_submission",
    "inspect_metric_report",
]
