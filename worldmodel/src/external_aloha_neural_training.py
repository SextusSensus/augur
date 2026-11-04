from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import time
from pathlib import Path
from typing import Any

import numpy as np

from src.variable_scene_reasoning_contract import canonical


OBJECTIVE_RECEIPT = "8f17c91f9caf1f3ba7e56dce92dfce1d05082a86d68af5976fff47bf093436b6"
OBJECTIVE_EVIDENCE = "c1ccff3e0a536a97646482b77cb2cd7a6900af94fa1766f8eb7a9a06ce784dda"


class ExternalAlohaNeuralTrainingError(ValueError):
    pass


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalAlohaNeuralTrainingError("training JSON input differs") from error
    if not isinstance(value, dict):
        raise ExternalAlohaNeuralTrainingError("training JSON root differs")
    return value


def _verify_content_addressed(value: dict[str, Any], key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise ExternalAlohaNeuralTrainingError(label + " differs")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual.astype(np.float64) - predicted.astype(np.float64)) ** 2)))


def _model(torch: Any, input_dimension: int) -> Any:
    return torch.nn.Sequential(
        torch.nn.Linear(input_dimension, 128),
        torch.nn.SiLU(),
        torch.nn.Linear(128, 128),
        torch.nn.SiLU(),
        torch.nn.Linear(128, 14),
    )


def _train_one(
    torch: Any,
    train_x: np.ndarray,
    train_y: np.ndarray,
    calibration_x: np.ndarray,
    calibration_y: np.ndarray,
    seed: int,
    optimizer_contract: dict[str, Any],
) -> tuple[Any, dict[str, Any]]:
    torch.manual_seed(seed)
    generator = torch.Generator(device="cpu")
    generator.manual_seed(seed)
    model = _model(torch, int(train_x.shape[1])).cpu()
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=float(optimizer_contract["learning_rate"]),
        weight_decay=float(optimizer_contract["weight_decay"]),
    )
    x = torch.from_numpy(np.ascontiguousarray(train_x, dtype=np.float32))
    y = torch.from_numpy(np.ascontiguousarray(train_y, dtype=np.float32))
    cx = torch.from_numpy(np.ascontiguousarray(calibration_x, dtype=np.float32))
    batch_size = int(optimizer_contract["batch_size"])
    epochs = int(optimizer_contract["epochs"])
    optimizer_steps = 0
    final_train_loss = float("nan")
    model.train()
    for _ in range(epochs):
        permutation = torch.randperm(x.shape[0], generator=generator)
        loss_sum = 0.0
        row_count = 0
        for start in range(0, x.shape[0], batch_size):
            indices = permutation[start : start + batch_size]
            prediction = model(x[indices])
            loss = torch.mean((prediction - y[indices]) ** 2)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            gradient_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), float(optimizer_contract["gradient_norm_clip"]))
            if not bool(torch.isfinite(gradient_norm)) or not bool(torch.isfinite(loss)):
                raise ExternalAlohaNeuralTrainingError("non-finite training value")
            optimizer.step()
            count = int(indices.numel())
            loss_sum += float(loss.detach()) * count
            row_count += count
            optimizer_steps += 1
        final_train_loss = loss_sum / row_count
    model.eval()
    with torch.inference_mode():
        calibration_prediction = model(cx).cpu().numpy()
    metric = {
        "seed": seed,
        "epochs_completed": epochs,
        "optimizer_steps": optimizer_steps,
        "final_normalized_train_mse": final_train_loss,
        "calibration_normalized_rmse": _rmse(calibration_y, calibration_prediction),
    }
    return model, metric


def train_external_aloha_neural_dynamics(
    objective_certificate_path: Path,
    objective_evidence_path: Path,
    bundle_root: Path,
    checkpoint_path: Path,
) -> dict[str, Any]:
    try:
        import torch
        from safetensors import safe_open
        from safetensors.torch import load_file, save_file
    except ImportError as error:
        raise ExternalAlohaNeuralTrainingError("PyTorch and SafeTensors are required") from error

    objective = _load_json(objective_certificate_path)
    _verify_content_addressed(
        objective,
        "training_objective_receipt_id",
        OBJECTIVE_RECEIPT,
        "worldmodel.round659.training-objective-certificate.v1",
        "training objective certificate",
    )
    evidence = _load_json(objective_evidence_path)
    _verify_content_addressed(
        evidence,
        "evidence_identity",
        OBJECTIVE_EVIDENCE,
        "worldmodel.round659.external-aloha-training-objective-evidence.v1",
        "training objective evidence",
    )
    if evidence.get("training_objective_receipt_id") != objective["training_objective_receipt_id"]:
        raise ExternalAlohaNeuralTrainingError("training objective lineage differs")
    if (bundle_root / "test-target.npy").exists():
        raise ExternalAlohaNeuralTrainingError("test target artifact exists")

    required = ("train-input.npy", "train-target.npy", "calibration-input.npy", "calibration-target.npy")
    hashes_before = {name: _sha256(bundle_root / name) for name in required}
    tx = np.load(bundle_root / "train-input.npy", allow_pickle=False)
    ty_native = np.load(bundle_root / "train-target.npy", allow_pickle=False)
    cx = np.load(bundle_root / "calibration-input.npy", allow_pickle=False)
    cy_native = np.load(bundle_root / "calibration-target.npy", allow_pickle=False)
    if tx.shape != (13965, 42) or ty_native.shape != (13965, 14) or cx.shape != (2793, 42) or cy_native.shape != (2793, 14):
        raise ExternalAlohaNeuralTrainingError("training tensor shape differs")
    if not all(np.isfinite(array).all() for array in (tx, ty_native, cx, cy_native)):
        raise ExternalAlohaNeuralTrainingError("training tensor contains non-finite values")

    input_mean = np.asarray(objective["normalization"]["input"]["mean"], dtype=np.float64)
    input_std = np.asarray(objective["normalization"]["input"]["std"], dtype=np.float64)
    target_mean = np.asarray(objective["normalization"]["target"]["mean"], dtype=np.float64)
    target_std = np.asarray(objective["normalization"]["target"]["std"], dtype=np.float64)
    if not np.array_equal(input_mean, tx.mean(axis=0, dtype=np.float64)) or not np.array_equal(target_mean, ty_native.mean(axis=0, dtype=np.float64)):
        raise ExternalAlohaNeuralTrainingError("frozen normalization differs")
    ntx = ((tx.astype(np.float64) - input_mean) / input_std).astype(np.float32)
    ncx = ((cx.astype(np.float64) - input_mean) / input_std).astype(np.float32)
    nty = ((ty_native.astype(np.float64) - target_mean) / target_std).astype(np.float32)
    ncy = ((cy_native.astype(np.float64) - target_mean) / target_std).astype(np.float32)

    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    started = time.monotonic()
    conditioned: list[dict[str, Any]] = []
    conditioned_models: dict[int, Any] = {}
    ablated: list[dict[str, Any]] = []
    ablated_models: dict[int, Any] = {}
    for seed in objective["seeds"]:
        model, metric = _train_one(torch, ntx, nty, ncx, ncy, int(seed), objective["optimizer"])
        with torch.inference_mode():
            normalized_prediction = model(torch.from_numpy(ncx)).numpy()
        native_prediction = normalized_prediction.astype(np.float64) * target_std + target_mean
        metric["calibration_native_rmse"] = _rmse(cy_native, native_prediction)
        conditioned.append(metric)
        conditioned_models[int(seed)] = model
    for seed in objective["seeds"]:
        model, metric = _train_one(torch, ntx[:, :14], nty, ncx[:, :14], ncy, int(seed), objective["optimizer"])
        with torch.inference_mode():
            normalized_prediction = model(torch.from_numpy(ncx[:, :14])).numpy()
        native_prediction = normalized_prediction.astype(np.float64) * target_std + target_mean
        metric["calibration_native_rmse"] = _rmse(cy_native, native_prediction)
        ablated.append(metric)
        ablated_models[int(seed)] = model

    selected = min(conditioned, key=lambda row: (row["calibration_native_rmse"], row["seed"]))
    selected_seed = int(selected["seed"])
    selected_model = conditioned_models[selected_seed]
    selected_ablation = min(ablated, key=lambda row: (row["calibration_native_rmse"], row["seed"]))
    selected_ablation_seed = int(selected_ablation["seed"])
    ablation_checkpoint_path = checkpoint_path.with_name("selected-aloha-state-only-ablation.safetensors")
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    def save_checkpoint(model: Any, path: Path, schema: str, seed: int, input_dimension: int) -> None:
        state = {key: value.detach().cpu().contiguous() for key, value in model.state_dict().items()}
        temporary = path.with_suffix(path.suffix + ".tmp")
        save_file(
            state,
            str(temporary),
            metadata={
                "schema": schema,
                "objective_receipt": OBJECTIVE_RECEIPT,
                "selected_seed": str(seed),
                "input_dimension": str(input_dimension),
                "output_dimension": "14",
            },
        )
        if temporary.stat().st_size > int(objective["resource_bounds"]["maximum_checkpoint_bytes"]):
            temporary.unlink(missing_ok=True)
            raise ExternalAlohaNeuralTrainingError("checkpoint exceeds frozen resource bound")
        if path.exists() and path.read_bytes() != temporary.read_bytes():
            existing_state = load_file(str(path), device="cpu")
            candidate_state = load_file(str(temporary), device="cpu")
            with safe_open(str(path), framework="pt", device="cpu") as existing_handle:
                existing_metadata = existing_handle.metadata()
            with safe_open(str(temporary), framework="pt", device="cpu") as candidate_handle:
                candidate_metadata = candidate_handle.metadata()
            tensors_match = existing_state.keys() == candidate_state.keys() and all(torch.equal(existing_state[key], candidate_state[key]) for key in existing_state)
            if not tensors_match or existing_metadata != candidate_metadata:
                temporary.unlink(missing_ok=True)
                raise ExternalAlohaNeuralTrainingError("existing checkpoint tensors or metadata differ from deterministic training output")
            temporary.unlink()
            return
        temporary.replace(path)

    save_checkpoint(selected_model, checkpoint_path, "worldmodel.round659.selected-aloha-residual-mlp.v1", selected_seed, 42)
    save_checkpoint(ablated_models[selected_ablation_seed], ablation_checkpoint_path, "worldmodel.round659.selected-aloha-state-only-ablation.v1", selected_ablation_seed, 14)

    values = np.asarray([row["calibration_native_rmse"] for row in conditioned], dtype=np.float64)
    baseline = objective["baseline_certificate"]
    acceptance = objective["calibration_acceptance"]
    coefficient_of_variation = float(values.std() / values.mean())
    calibration_accepted = bool(
        np.isfinite(values).all()
        and selected["calibration_native_rmse"] <= acceptance["maximum_rmse_fraction_of_persistence"] * baseline["persistence_calibration_rmse"]
        and selected["calibration_native_rmse"] <= acceptance["maximum_rmse_fraction_of_servo_gain"] * baseline["servo_gain_calibration_rmse"]
        and coefficient_of_variation <= acceptance["maximum_seed_rmse_coefficient_of_variation"]
    )
    hashes_after = {name: _sha256(bundle_root / name) for name in required}
    if hashes_after != hashes_before:
        raise ExternalAlohaNeuralTrainingError("training mutated source tensors")
    result = {
        "schema": "worldmodel.round659.external-aloha-neural-training-certificate.v1",
        "status": "calibration-accepted" if calibration_accepted else "calibration-rejected",
        "training_objective_receipt_id": objective["training_objective_receipt_id"],
        "training_objective_evidence_identity": evidence["evidence_identity"],
        "framework": {"name": "pytorch", "version": torch.__version__, "python": platform.python_version(), "device": "cpu"},
        "deterministic_algorithms": True,
        "torch_threads": 1,
        "conditioned_runs": conditioned,
        "state_only_ablation_runs": ablated,
        "models_trained": len(conditioned) + len(ablated),
        "optimizer_steps_completed": sum(row["optimizer_steps"] for row in conditioned + ablated),
        "selected_seed": selected_seed,
        "selected_ablation_seed": selected_ablation_seed,
        "selection_metric": "calibration_native_rmse",
        "selected_calibration_native_rmse": selected["calibration_native_rmse"],
        "best_state_only_calibration_native_rmse": min(row["calibration_native_rmse"] for row in ablated),
        "seed_rmse_coefficient_of_variation": coefficient_of_variation,
        "persistence_calibration_rmse": baseline["persistence_calibration_rmse"],
        "servo_gain_calibration_rmse": baseline["servo_gain_calibration_rmse"],
        "calibration_accepted": calibration_accepted,
        "checkpoint_file": checkpoint_path.name,
        "checkpoint_sha256": _sha256(checkpoint_path),
        "checkpoint_bytes": checkpoint_path.stat().st_size,
        "ablation_checkpoint_file": ablation_checkpoint_path.name,
        "ablation_checkpoint_sha256": _sha256(ablation_checkpoint_path),
        "ablation_checkpoint_bytes": ablation_checkpoint_path.stat().st_size,
        "source_tensor_sha256": hashes_before,
        "wall_clock_seconds_observed": time.monotonic() - started,
        "train_rows_read": 13965,
        "calibration_rows_read": 2793,
        "test_input_rows_read": 0,
        "test_target_rows_read": 0,
        "test_targets_opened": False,
        "test_metrics_computed": False,
        "neural_training_executed": True,
        "visual_features_used": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["training_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalAlohaNeuralTrainingError", "train_external_aloha_neural_dynamics"]
